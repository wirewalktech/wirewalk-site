---
layout: post
title: "Separate TCP receive-queue backpressure from HPC storage fabric congestion"
seo_title: "HPC TCP Storage Troubleshooting: Recv-Q, Socket Memory and App Progress"
description: "Use directed TCP socket snapshots, an isolated loopback known-answer fixture and application progress to distinguish receiving-process backpressure from fabric limits."
summary: "A native Linux TCP loopback fixture proves that queued receive bytes can accumulate without a physical fabric and drain when the receiving application resumes."
date: "2027-01-01T20:36:14-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-tcp-storage-receive-queue-backpressure/
tags: [HPC, Ethernet, TCP, Storage Networking, Socket Memory, Observability, Troubleshooting]
content_type: Technical guide
domain: High-speed networking
reference_topics: [networking, storage, os-kernel, observability, reliability, benchmarking]
---

A storage client is stalled, network throughput is disappointing, and the fabric team sees a busy interface. Before changing queue weights, NIC buffers or link capacity, identify which endpoint is failing to progress. TCP flow control, congestion control and application consumption are distinct mechanisms. A storage gateway that stops reading a socket can retain bytes in its receive queue even if there is no physical link or congestion point between it and the sender.

This guide is for conventional TCP-based storage traffic, such as supported TCP client or gateway paths; it is not a diagnostic for a native RDMA data path. The documentation baseline is [iproute2 6.15.0-1 ss(8)](https://manpages.debian.org/trixie/iproute2/ss.8.en.html), [Linux man-pages 6.9.1 tcp(7)](https://manpages.debian.org/trixie/manpages/tcp.7.en.html) and [socket(7)](https://manpages.debian.org/trixie/manpages/socket.7.en.html). The small Linux loopback fixture was actually run using Python 3.12.16 and iproute2 6.15.0. It is an application-consumption observation, not a network bandwidth, retransmission, receive-window saturation or storage performance benchmark.

## Make the endpoint and queue identity explicit

In an established TCP connection, the receive queue describes data waiting to be consumed by the receiving application, and the send queue describes data still pending acknowledgment in the conventional socket reporting interpretation. See also the [Linux netstat(8) queue descriptions](https://manpages.debian.org/trixie/net-tools/netstat.8.en.html). The same columns have different meanings on listening sockets: do not compare a listening backlog to bytes awaiting reads on an established connection.

Direction matters. For a storage write from a compute client to a gateway, the client's sending queue and gateway's receive queue are two different observations of one direction; the same connection could simultaneously carry server acknowledgments or application status in the reverse direction. On a storage read the bulk data direction reverses. A full receive queue on the host that is actually sending the bulk data may concern an independent response or control stream.

Linux ss can also show socket memory accounting using the -m option. For example, the documented rmem_alloc and rcv_buf fields describe memory allocated for receiving packets and the receive memory allowance respectively. They are memory-accounting values, not identical to user payload bytes in Recv-Q. Kernel overhead and buffering behavior can prevent a simple direct equivalence. The TCP internal statistics presented with -i include fields such as RTT and congestion window when supported. Preserve the units: the documented RTT values are in milliseconds. An increased send queue could arise from queued unsent work, unacknowledged transmissions or a lack of receiving credit, among other causes; it is not an independent proof of packet loss.

| Candidate mechanism | Evidence to seek at the two endpoints | Other evidence required |
| --- | --- | --- |
| Receiving application cannot drain its socket | Persistent receive queue or repeated growth before consumption, correlated with slow application progress. | Worker scheduling, CPU contention, process state, downstream write completion and actual receive handling. |
| Sending application has not supplied enough data | Little sender activity during an expected transfer, without queued data at the receiver. | Input readiness, producer or disk read latency, request concurrency and blocked-thread state. |
| Actual network degradation | Transport behavior changes under otherwise comparable offered work. | Per-path link errors, loss or congestion telemetry, RTT or retransmission observations where supported, plus workload progress. |
| Storage service is waiting elsewhere | Application request remains open while both queues may be empty or intermittent. | Gateway queueing, metadata or disk dependency, remote service logs and complete operation ledger. |

A single queue snapshot cannot distinguish all of these. Take repeated bounded observations with the correct connection identity and stage timestamps. Keep the application result and its timing as the primary performance denominator.

## Create a safe known-answer receive-queue fixture

The following Python 3 fixture binds an ephemeral loopback port on the local machine and opens exactly one connection. It sends 32 KiB, deliberately waits before reading, observes its own established receiving socket, then drains the data and compares every byte. No external interface, external host, raw socket or fabric equipment is involved, and the operation times out rather than creating indefinite traffic. Run only where local loopback tests are authorized. The state selection requires the full endpoint port pair, not merely the service port.

Save as queue-probe.py. It polls a bounded three-second interval for the expected queue state and verifies the payload before reporting completion; if visibility is missing, it does not report fabricated zeros.

```python
import socket, subprocess, time

def queue(sock):
    port = sock.getsockname()[1]
    peer = sock.getpeername()[1]
    selector = f"sport = :{port} and dport = :{peer}"
    raw = subprocess.check_output(["ss", "-Htn", selector], text=True, timeout=3)
    rows = raw.splitlines()
    if len(rows) != 1:
        raise AssertionError("expected one isolated connection")
    state, rx, tx, *_ = rows[0].split()
    assert state == "ESTAB"
    return int(rx), int(tx)

def await_rx(sock, want):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        rx, tx = queue(sock)
        if rx == want:
            return rx
        time.sleep(0.02)
    raise RuntimeError(f"Recv-Q did not reach {want}")

with socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    listener.settimeout(3)
    with socket.create_connection(listener.getsockname(), timeout=3) as sender:
        receiver, _ = listener.accept()
        with receiver:
            receiver.settimeout(3)
            payload = bytes(range(256)) * 128  # 32 KiB
            assert await_rx(receiver, 0) == 0
            sender.sendall(payload)
            print("withheld reader Recv-Q bytes:", await_rx(receiver, len(payload)))
            got = bytearray()
            while len(got) < len(payload):
                data = receiver.recv(len(payload) - len(got))
                if not data:
                    raise RuntimeError("unexpected EOF")
                got.extend(data)
            print("drained reader Recv-Q bytes:", await_rx(receiver, 0))
            assert payload == got
            print("received payload bytes verified:", len(got))
```

The actual January 1, 2027 local execution returned:

```console
$ python --version; ss -V; uname -r; python queue-probe.py
Python 3.12.16
ss utility, iproute2-6.15.0
6.18.64
Cannot open netlink socket: Operation not permitted
Cannot open netlink socket: Operation not permitted
Cannot open netlink socket: Operation not permitted
withheld reader Recv-Q bytes: 32768
drained reader Recv-Q bytes: 0
received payload bytes verified: 32768
```

The restricted execution environment reported the netlink messages shown above, but ss still returned the established connection rows with changing queue values, and the byte-level fixture assertions passed. The transport observation is deliberately limited to those queue values. On another host, insufficient visibility might prevent even that observation; treat missing output or a failed command as unavailable and use the provider-approved telemetry mechanism. Do not infer extended TCP statistics were accessible in this fixture.

The withholding behavior caused queued payload bytes without using a physical network. After the receiver read the data, the queue drained and the data matched. This illustrates only one causal mechanism under deliberately constrained conditions. It does not prove that the receive window was exhausted, that memory limits were met, or that any production storage queue stems from the same cause.

## Capture a production-like test without modifying QoS

Use an authorized reserved cluster or staging allocation with a synthetic file read/write workload and a known data checksum. Identify the actual source and destination sockets from approved endpoint logs or the staging test's known endpoint addresses. Commands below illustrate a numeric endpoint-specific read, with no modifications to the kernel or network:

```bash
: "${PORT:?Set the isolated authorized local TCP port}"
: "${PEER:?Set the isolated authorized peer TCP port}"
date -u +%FT%TZ
ss -Htinm "sport = :$PORT and dport = :$PEER"
```

Verify that exactly the intended connections were selected; if addresses are reused or there are multiple processes with identical port pairs on different interfaces, add the necessary documented endpoint filters. In a multi-connection storage client, inventory each relevant flow and retain the direction of both request and payload, not just the largest observed queue. Repeat using matched collection intervals at both endpoints and align observations with the request ledger.

Test a single bounded operation first, then the intended concurrency with approved capacity. Collect scheduler and process CPU/pressure, client request progress, gateway request state, provider-specific network and storage metrics and operation completion. Collect only approved diagnostic data and avoid payload inspection or exporting other tenants' connection information. Use the same configured mount, endpoint, request geometry and offered work when comparing a changed client or server.

## Decide where to tune

If the receiver's queue grows consistently while the receiving process is blocked on storage or CPU, a link upgrade alone may leave the bottleneck unchanged. Resolve that consumer dependency and repeat the whole transfer, including synchronization and correctness checks where required. If queues remain low, tracing where the process waits and whether the workload actually issues work may be more valuable than raising socket memory. Conversely, if independent transport and switch evidence shows congestion or errors, investigate the path with the fabric owner and repeat under matched demand.

Do not change socket buffers, kernel TCP settings or queue policy to conceal an application stall without documenting defaults and resource implications. Larger buffer allowances consume memory across many connections and can merely relocate the queue. An acceptance gate requires correctly completed operations, request/service latency within the declared bound, and no unjustified increase in host or network pressure. If the candidate fails, return to the previous supported configuration in staging and verify the healthy control. A visible socket queue is an observation, not itself a root-cause diagnosis or a purchase recommendation.

Primary references: [ss(8)](https://manpages.debian.org/trixie/iproute2/ss.8.en.html), [tcp(7)](https://manpages.debian.org/trixie/manpages/tcp.7.en.html), [socket(7)](https://manpages.debian.org/trixie/manpages/socket.7.en.html), and [netstat(8)](https://manpages.debian.org/trixie/net-tools/netstat.8.en.html); reviewed January 1, 2027.

Read next: [NFS nconnect workload validation](/writing/nfs-nconnect-workload-validation/), [HPC LACP storage service admission](/writing/hpc-lacp-storage-service-admission/), [when storage is actually the fabric](/writing/when-storage-is-actually-the-fabric/).

Related engineering method: [Validate TCP checkpoint frame boundaries before crediting delivered work](/writing/hpc-tcp-checkpoint-frame-integrity-admission/).

Related engineering method: [Qualify TCP user-timeout policies before HPC checkpoint recovery](/writing/hpc-tcp-user-timeout-recovery-contract-qualification/).
