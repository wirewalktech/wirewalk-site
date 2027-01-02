---
layout: post
title: Qualify TCP user-timeout policies before HPC checkpoint recovery
seo_title: 'HPC TCP User Timeout: Socket Inheritance and Recovery Contracts'
description: Test per-connection TCP_USER_TIMEOUT inheritance, distinguish lack of transport progress from application failure, and design bounded checkpoint recovery experiments.
summary: Native Linux loopback option readbacks and a short positive payload test support a controlled target qualification plan without claiming observed timeout or network-failover performance.
date: "2027-01-02T05:38:44-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-tcp-user-timeout-recovery-contract-qualification/
tags: [HPC, Linux, TCP, Checkpoints, Recovery, Acceptance]
content_type: Technical guide
domain: HPC storage and workload transport recovery
reference_topics: [networking, storage, reliability, benchmarking]
---

A checkpoint collector receiving many shards over an Ethernet transport must eventually decide that a connection is no longer making enough progress. The collector needs that judgment early enough to protect a recovery objective, but late enough to tolerate the interruption it was designed to survive. If the server retains each failed connection for longer than its buffer lease, data must perhaps be discarded before the client knows about it. If timeout is too aggressive, routine storage backpressure can trigger retries from healthy jobs, consume capacity and amplify the original stall. Neither a smaller timer setting nor a listener that successfully starts is sufficient evidence of robust recovery.

For Linux TCP, the [Linux man-pages tcp(7) reference](https://man7.org/linux/man-pages/man7/tcp.7.html) documents TCP_USER_TIMEOUT, introduced in Linux 2.6.37. The nonzero value is expressed in milliseconds. It limits the period that transmitted data may remain unacknowledged, or buffered data may remain untransmitted because the remote receive window is zero, before TCP closes the connection and reports ETIMEDOUT. Zero selects the system default. The documented option is effective in synchronized TCP connection states; it does not change when retransmissions occur or when a keepalive probe is sent. When used with keepalive, the manual describes its role in overriding keepalive for the decision to close a connection due to keepalive failure. Do not treat it as an application transaction timer, an idle timer that creates its own traffic, or a SYN connection-establishment deadline.

The scope here is a Linux process or service using TCP, not a generic network-wide quality-of-service directive. The option does not directly govern RDMA Queue Pairs, a GPU collective backend using a different transport, or QUIC streams. Identify the actual data path before trying to change a timeout. This is a qualification procedure, not a recommendation to change TCP defaults for an entire cluster.

## Partition the recovery contract

Define the operation boundaries before deciding the timeout value. A data producer can stop making progress at several unrelated points. It can be alive but unable to allocate a serialization buffer; the sender can have bytes queued to TCP; the remote kernel can acknowledge bytes while an application has not consumed them; the receiver can consume a shard and still be waiting for its backing filesystem; or a verified artifact can be ready while the transaction coordinator has not durably accepted its generation. These are not the same condition.

| Boundary | Evidence needed | What is not established |
| --- | --- | --- |
| Producer submits a frame | Generation ID, offset, declared length and digest | Peer receipt or durable content |
| Sender transport stalls | Socket-specific settings, interface and TCP queue observations | Cause of stall or end-to-end result |
| Receiver acknowledges bytes | Transport delivery evidence from that connection | Application completion |
| Receiver accepts frame | Length, digest, identity and independent frame check | Commit of complete checkpoint |
| Transaction accepted | Persisted generation manifest and all required shard identities | Availability of unrelated replicas |
| Recovery finishes | Independent reopen/restart verification and elapsed time | Future reliability under other failures |

Use separate monotonic application deadlines for the stages that require them. In particular, if a TCP peer has acknowledged every byte and remains connected while a backend storage transaction hangs, TCP_USER_TIMEOUT need not expire: there is no outstanding transport progress for this mechanism to constrain. The application needs an independent completion deadline with an idempotent operation contract. Conversely, a timed-out sender is not evidence that the receiver has no state. It may have staged part of the generation or completed an operation for which the acknowledgement did not get back. Retry must reconcile a stable generation ID; it must not assume failure means the operation never happened.

Distinguish three timers in logs: a connect deadline, a transport-progress policy and an end-to-end stage/transaction deadline. Record their units and where each is set. Python 3.12's [socket API](https://docs.python.org/3.12/library/socket.html) exposes setsockopt and getsockopt, and Python socket.settimeout controls the behavior of Python blocking operations. This latter setting is not a replacement for reading the Linux TCP option. A Python operation timeout and an eventual kernel ETIMEDOUT are different outcomes even when both indicate that the workload did not complete.

## Prove which connections have the intended policy

A service often initializes one socket in its main listener and additional connections in worker processes or distinct client libraries. The Linux documentation states that the accepted TCP socket inherits TCP_USER_TIMEOUT from the listener when it was set there. Read back the live accepted socket in the application or approved test instrumentation because each new socket can also be configured independently. Another listener, a connection pool or a worker-specific library may use a different policy. A running service can also retain older established connections after a configuration reload. Do not assume updating the restart configuration modifies every connected socket.

The controlled fixture below binds a single loopback listener, opens exactly two sequential test client connections to its assigned ephemeral port, reads the listener and child settings, changes one child socket's setting and sends one byte. It uses local Linux Python sockets, entirely inside the fixture, with bounded Python operation timeouts. It neither creates a non-loopback connection nor modifies network interfaces, routes, sysctls, container limits or scheduler state. The numbers are chosen for straightforward inheritance checks, not operational timeout recommendations. Save as tcp_timeout.py. This exact code ran with Linux 6.18.64 and Python 3.12.16; it intentionally does not induce packet loss or wait for a kernel timeout.

```python
import socket

def value(s):
    return s.getsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT)

def set_timeout(s, milliseconds):
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT, milliseconds)
    assert value(s) == milliseconds

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
    listener.settimeout(3)
    set_timeout(listener, 1800)
    listener.bind(("127.0.0.1", 0))
    listener.listen(2)
    with socket.create_connection(listener.getsockname(), timeout=3) as c1:
        s1, _ = listener.accept()
        with s1:
            assert value(s1) == 1800
            print("first accepted socket inherited 1800 ms")
            set_timeout(s1, 2400)
            assert value(listener) == 1800
            print("socket-specific override 2400 ms; listener still 1800 ms")
            c1.sendall(b"v")
            assert s1.recv(1) == b"v"
    with socket.create_connection(listener.getsockname(), timeout=3) as c2:
        s2, _ = listener.accept()
        with s2:
            assert value(s2) == 1800
            set_timeout(s2, 0)
            print("next accept inherited 1800 ms; 0 restores default policy")
print("configuration and payload controls: PASS")
```

```console
$ python --version
Python 3.12.16
$ python tcp_timeout.py
first accepted socket inherited 1800 ms
socket-specific override 2400 ms; listener still 1800 ms
next accept inherited 1800 ms; 0 restores default policy
configuration and payload controls: PASS
```

All readbacks matched the requested configuration. Changing the first accepted connection did not change the listener or the later accepted connection. The positive one-byte transfer only verifies the local connection was functional in that control; it is not a benchmark. Setting the next connection to zero asked for the Linux default without measuring the duration of that default. No test of kernel ETIMEDOUT timing, application reconciliation, real load or network-device fault was performed here.

## Design the target experiment before choosing a value

Run a dedicated test reservation or disposable pair of nodes on a physically isolated fault-injection path using the exact intended kernel, socket library and workload image. Agree on the outage duration and workload deadline with the infrastructure owner. Do not experimentally block links or modify qdiscs on the production cluster or a shared network. Use test-only accounts, empty test directories and a unique synthetic checkpoint generation. Verify and document the topology, endpoint addresses, interface paths, kernel versions, close/error semantics and whether a proxy or load balancer terminates TCP independently. If an external service termination point exists, the client setting may not govern the upstream connection.

Capture the configured values from both endpoints, including actual returned timeout option values and any independently configured keepalive policy. Capture the application operation timeout and retry policy separately. For target observations only, in the permitted test namespace, inventory kernel and socket state with:

```bash
uname -r
ss -tin
```

These are proposed read-only target commands, not executed against a cluster. Filter the output to the test tuple at collection time where supported by the installed tool version. Retain state, direction and the observations of retransmission or queue behavior alongside application progress counters. A large queue, a retransmission or an idle socket alone cannot establish that timeout failed, nor identify which fabric or storage component caused the underlying stall.

Use these independent phases and restore the clean test baseline between them:

1. **Healthy reference:** transfer the same bounded generation at the approved offered workload. Exercise startup and at least two new connection lifecycles. Verify identical accepted content, intended option readbacks and no spurious reconnects. Repeat with a long-lived pooled connection if the production design uses it.
2. **Acknowledgement progress interruption:** in the preapproved device or isolated network failure emulator, interrupt one test flow and retain a continuous event record. Test durations below and above the candidate transport limit without assuming exact millisecond expiration. Verify which side closes, the actual recorded errno or exception and the observed delay relative to loss of progress. Capture TCP state so a connect error is not inadvertently counted as a synchronized connection loss.
3. **Receiver backpressure:** pause the synthetic receiving process after the connection exists and fill only the predeclared bounded send budget. Verify whether the remote window actually closes. Test a short pause and a sustained pause; no experiment is valid if the workload never exhausted the receiving capacity and transport could still make progress. Distinguish an application write deadline from actual TCP close.
4. **Acknowledged bytes without completed artifact:** allow the receiver to read bytes, validate the frame and deliberately delay the synthetic commit response beyond the application deadline. Verify the application-level mechanism rejects or reconciles this case, even if TCP remains established.
5. **Recovery:** restore the isolated path and let the application reconcile the same original operation identity. Do not simply send new duplicate data with new logical shard IDs. Introduce an intentionally incomplete response and an intentionally duplicate request during separate runs. Only credit one validated artifact per expected generation.

Choose candidate values from the demonstrated recovery and interruption envelope, not a generic recommendation. The intended interruption tolerance should leave room for host scheduling delays, receive pressure, and reconnect/retransmit behavior; the overall stage deadline must leave enough of its budget for reconnection, reconciliation, data revalidation, and any required restart. If these deadlines conflict, there may not be a valid socket-only solution. Redesign buffering, failure isolation or the storage protocol before shortening the timer.

Measure accepted generations per useful allocated worker-hour, tail recovery duration measured against a declared monotonic trigger, number of connections and retries, and number of discarded or duplicate staged bytes. Report actual errors, timeouts and censored runs rather than hiding uncompleted work. Compare only matched workloads with the same generation length, client library, receiver budget, offered rate, validation criteria and failure schedule. Do not attribute differences to the kernel option when several settings changed in the same experiment.

## Admission, rollback and adjacent paths

Accept the intended service revision only when every intended data socket has an evidenced policy, supported interruption cases recover without redundant committed work, and persistent failures stay within the full operational recovery contract. A false success from an accepted socket, or an application silently discarding completed state after an error, is a release blocker. Reject measurements from a path where the configured value was never observed on the actual connection. For rollout, use a small canary and separate established sockets from new post-rollout connections in observations.

If the candidate fails, stop submitting synthetic work, remove only the authorized isolation/fault injection, reclaim test generations through their fixture-specific cleanup mechanism, and restore the approved prior application configuration in staging. Recreate connections deliberately when required to prove they use the restored policy. Confirm a clean healthy reference before admitting scheduled work. Do not blindly restart a production network service or truncate existing checkpoints.

The related [TCP receive-queue backpressure qualification](/writing/hpc-tcp-storage-receive-queue-backpressure/) explains why a receiving application can dominate transport queue symptoms. The separate [TCP checkpoint frame-integrity qualification](/writing/hpc-tcp-checkpoint-frame-integrity-admission/) covers bounded message content and EOF. Use both to separate transport liveness, complete frame identity and final accepted work when testing the timeout policy.
