---
layout: post
title: Qualify UNIX control-socket identity before HPC worker handoff
seo_title: 'HPC Worker IPC: UNIX Socket Peer Credential Acceptance'
description: Test the difference between a connected UNIX socket credential and the identity of a later process sending a workload-control message.
summary: A native Linux socketpair fixture proves that passing a connected descriptor to another process preserves its original peer credentials; admission must therefore account for descriptor custody.
date: "2027-01-02T03:31:25-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-unix-peer-credential-handoff-qualification/
tags: [HPC, Linux, UNIX sockets, IPC, Accelerator workers, Acceptance]
content_type: Technical guide
domain: HPC systems and workload isolation
reference_topics: [os-kernel, networking, security, reliability, benchmarking]
---

An accelerator host often needs a local control interface among its model executor, staging service and job supervisor. A scientific workstation might similarly pass a connection to a newly spawned pipeline worker. UNIX-domain sockets are attractive because the control exchange need not traverse the routed GPU fabric. Their identity and lifetime semantics, however, differ from a network login. A socket can remain usable after handoff to a process that did not originally establish the connection.

In a multi-tenant training node, that distinction is especially important. Suppose a launcher preconnects to a model manager, passes an endpoint to a child process and exits. The manager may continue to receive control messages even when the launcher no longer exists. If it uses the original peer PID to associate every message with the original process, the service has conflated connection establishment with current possession. In contrast, a private, intentionally delegated control connection can be useful if its authority is bounded to one assigned workload and its custody is explicit.

The [Linux man-pages 6.20 unix(7) manual](https://man7.org/linux/man-pages/man7/unix.7.html) documents SO_PEERCRED: a read-only option returning credentials that existed when the applicable connect, listen or socketpair call occurred. It is not an identity callback for each write. The same manual describes SO_PASSCRED and SCM_CREDENTIALS for message ancillary credentials; that is a different interface and requires its own receive-side validation and truncation handling. This guide specifically qualifies a connected AF_UNIX stream socket's peer record. It is not a generic authentication implementation, nor does it establish that another process is malicious simply because it inherited an endpoint.

## Establish the control boundary before measuring deployment speed

The acceptance question is who is authorized to perform which operation, not only whose UID matches. A cluster service might distinguish a workload-local action such as reporting a completed stage from an operator action such as changing physical device allocation. Do not give both privileges to the same undifferentiated socket role. Associate the service with a known node, allocation attempt, authorized control scope, and the lifetime of that scope. An explicit allocation identifier is not a secret and is not sufficient by itself for authentication.

A normal service-owned listening socket and a launcher-created socketpair implement different custody models. In the former, the accepted connection is established by a client; in the latter, the creator can delegate the connected endpoint to a child, perhaps before that child has completed environment setup. An implementation must document which model it uses.

| Stage | Retained evidence |
| --- | --- |
| Create endpoint | Service ownership, generation identifier, access scope, intended peer lifecycle |
| Establish connection | Kernel peer credential observation and expected relationship to allocation context |
| Delegate connected endpoint | Explicit recipient and authorized operation set; inherited-descriptor inventory |
| Receive command | Parsed message, current generation, role, request freshness and expected action |
| Retire allocation | Connection invalidation and verified cleanup, including surviving references |

Define the permissible actions up front and test negative paths using a disposable account and isolated host. A peer UID can be shared by multiple cooperating processes and can also represent different roles inside a single job. A numerical PID can be reused after exit. Never recover authorization by scanning arbitrary current host processes for a matching recycled PID. If your security design depends on a currently live process, design an appropriate process-lifetime reference and prove that it corresponds to the authorized connection. The [worker pidfd completion guide](/writing/hpc-worker-pidfd-completion-qualification/) provides a related but separate lifecycle fixture.

## Native descriptor-handoff control

The following local test uses Python 3.12's [socket interface](https://docs.python.org/3.12/library/socket.html). It creates both connected endpoints in the parent, then explicitly passes one endpoint to a short-lived child with subprocess pass_fds. This is a deliberately selected delegation, not an unauthorized inheritance demonstration. The test prints only relationships instead of host credentials or numerical process identifiers.

The connected credential record is unpacked using the native Linux struct ucred layout of three integer fields; this fixture was exercised on x86-64 Linux 6.18.64 and Python 3.12.16. Do not blindly use that packing on unrelated operating systems. The relevant Linux socket option is recorded in the [Linux v6.18 socket UAPI definitions](https://raw.githubusercontent.com/torvalds/linux/v6.18/include/uapi/asm-generic/socket.h); the manual above specifies the returned credential structure. The environment permitted socketpair but denied creation of a separately bound AF_UNIX listener with EPERM. Thus the observed result is restricted to the socketpair handoff. A fresh path-based client connection is a separate staging test.

Save as peer.py. The child returns a harmless fixed string and the parent closes its own redundant sender endpoint so EOF is observable. The fixture uses a bounded timeout and no production service, accelerator, network transmission or credential changes.

```python
import os
import socket
import struct
import subprocess
import sys

def cred(sock):
    raw = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED,
                          struct.calcsize("3i"))
    return struct.unpack("3i", raw)

if len(sys.argv) > 1:
    with socket.socket(fileno=int(sys.argv[1])) as s:
        s.sendall(b"role=worker")
    raise SystemExit(0)

rx, tx = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
with rx, tx:
    rx.settimeout(3)
    pid, uid, gid = cred(rx)
    assert pid == os.getpid()
    assert uid == os.getuid() and gid == os.getgid()
    print("original peer PID is creator:", pid == os.getpid())
    print("original peer UID/GID match:", uid == os.getuid() and gid == os.getgid())
    with subprocess.Popen([sys.executable, __file__, str(tx.fileno())],
                          pass_fds=(tx.fileno(),)) as proc:
        tx.close()
        chunks = []
        while chunk := rx.recv(64):
            chunks.append(chunk)
        assert proc.wait(timeout=3) == 0
        now = cred(rx)[0]
        assert b"".join(chunks) == b"role=worker"
        assert now == os.getpid() and now != proc.pid
        print("child payload:", b"".join(chunks).decode())
        print("peer PID still creator:", now == os.getpid())
        print("peer PID identifies actual child sender:", now == proc.pid)
```

```console
$ python peer.py
original peer PID is creator: True
original peer UID/GID match: True
child payload: role=worker
peer PID still creator: True
peer PID identifies actual child sender: False
```

The payload arrived intact from the spawned child and the historical peer PID still named the creator. This is expected documented behavior, not a broken credential implementation. It demonstrates precisely why a service cannot use that record as a per-message sender proof following delegation. Nor did the test measure latency, scheduler overhead or exploit an access-control failure.

## Translate the result to host staging

Before accepting a deployment on an isolated GPU node, collect the actual launcher and service versions, process model, endpoint creation method and namespace arrangement. If a path-bound socket is used, check the resolved socket path and its parent directory ownership and permissions under the site policy. Linux also supports abstract socket names with different pathname permission behavior; do not assume protections of a directory apply there. Do not enable a public listener or use an existing production socket for testing.

With disposable identities, first make a connection that follows the intended launch pathway. Record peer credential relationships on the receiving service. Send a harmless status request and verify it is authorized only for the expected allocation. Attempt an out-of-scope request using the same connection. It should fail without changing workload state. Repeat the authorized request after the workload epoch is retired; it must fail or be rejected as stale. Distinguish service refusal from inability to establish a socket; that difference is essential when diagnosing which control is operating.

Run a second control where a connected descriptor is deliberately transferred to an authorized child, if your architecture supports that operation. Verify that the delegation is recognized according to the service policy. If delegation is prohibited, confirm that the launch path does not leak descriptors into unrelated subprocesses and that the service's lifetime mechanism invalidates authority when intended. Descriptor close-on-exec handling is essential but not universal: deliberate subprocess descriptor passing bypasses the default close-on-exec policy, exactly as the fixture shows.

Use a service-defined response code and audit reason to distinguish authorization failures from protocol errors. Ensure every message carries a generation, operation and request identifier where appropriate, and that the protocol has bounded parsing, a timeout and an explicit end-of-stream interpretation. Do not accept a partial command after EOF; the related [checkpoint TCP framing guide](/writing/hpc-tcp-checkpoint-frame-integrity-admission/) illustrates why stream framing is independent of connectivity even though its data path is different.

If requirements truly need sender credentials on every message, investigate documented ancillary credential support and design the transport/protocol explicitly around it. Do not switch to a datagram socket and assume reliable ordering, loss behavior or application message compatibility without separate evidence. Also retain access controls outside the message; credential-bearing messages do not replace service isolation or a scheduler's allocation ownership.

## Decision and rollback

Approve the control path only when the launch model, credentials, permitted scope, generation and descriptor custody agree in the positive case, and deliberately out-of-scope and expired operations are rejected. Record the ABI, service image and configuration revision. A user furnishing a UID in a message is not equivalent to a kernel observation; a kernel observation is not equivalent to an authorization decision for an arbitrary command. Where two workloads have the same UID, address the shared-principal boundary explicitly instead of relying on a UID-only filter.

For rollback, disable the new delegation path for the isolated cohort, close both sides of the staging connections, remove only the disposable socket directory if one was created, and restore the previously validated worker launcher and service image. Verify that no stale allocation retains control authority after restart. Do not repair a failure by relaxing socket permissions or silently extending endpoint lifetime. The acceptance report should describe the exact cohort tested, the negative controls and the difference between connection credentials and message authority. Fleet rollout remains contingent on validating the actual listener and namespace arrangement, which this local fixture could not exercise.
