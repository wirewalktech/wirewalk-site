---
layout: post
title: Qualify TCP zero-copy completion before reusing HPC checkpoint buffers
seo_title: "Linux MSG_ZEROCOPY: TCP Send Buffer Lifetime and Completion Validation"
description: Validate Linux TCP zero-copy completion cookies, partial sends, copied fallbacks and separate receiver acknowledgement when staging HPC checkpoint shards.
summary: A native bounded loopback probe validates one completion and exact receiver bytes; an independent modular ledger rejects premature reuse and duplicate completions.
date: "2027-01-02T07:33:42-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-tcp-zerocopy-buffer-retirement-qualification/
tags: [HPC, Linux, TCP, Zero Copy, Checkpoint, Networking, Benchmarking]
content_type: Technical guide
domain: HPC checkpoint network transport and host memory retirement
reference_topics: [networking, os-kernel, storage, reliability, benchmarking]
---

A checkpoint or scientific-data service may use large TCP transfers to move host-resident chunks to another node. Reducing host copies is attractive when those transfers compete with compression, CPU-side analysis or accelerator staging. But a send system call returning a positive byte count is no longer necessarily the point at which an application can overwrite its original memory. Treat the zero-copy completion as a separate retirement boundary. If a buffer pool incorrectly reuses bytes from an in-flight range, the receiver can obtain data from two generations, and the apparent transfer-rate improvement is meaningless.

The contract is documented in Linux v6.12 [MSG_ZEROCOPY](https://www.kernel.org/doc/html/v6.12/networking/msg_zerocopy.html). Enabling SO_ZEROCOPY on the socket and sending with MSG_ZEROCOPY requests copy avoidance and establishes a completion-notification contract; it does not require that the kernel actually avoid copies. Linux may defer and ultimately copy a buffer. This guide covers an IPv4 TCP host-memory sender, not GPUDirect, RDMA, UDP, a file-system direct-I/O guarantee or a durable checkpoint write. The included Python fixture ran against local Linux 6.18.64, not the v6.12 documentation baseline or a production network. It intentionally uses a single loopback transfer and demonstrates copied completion, not physical NIC copy avoidance.

## Retire bytes using a successful-send roster

On a newly created socket, keep an independent counter for successful, nonzero flagged send calls. The counter is unsigned 32-bit and wraps. Its units are send invocation, not payload bytes or protocol segments. A failed flagged call and a zero-length flagged call do not advance it. A successful partial send is one counter increment for the accepted portion; the remainder still belongs to the application, but if the same backing buffer also contains the in-flight prefix, the owner must protect that shared memory from mutation. An unflagged copying send follows its ordinary send contract; it must not be assigned a zero-copy cookie.

The kernel completion arrives through the socket error queue. Parse the complete ancillary data with bounds checks; for this IPv4 TCP case expect SOL_IP/IP_RECVERR and the SO_EE_ORIGIN_ZEROCOPY origin with zero error. The [v6.12 UAPI error-queue definitions](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/uapi/linux/errqueue.h) define the extended error structure and origin/code constants. Its notification's ee_info and ee_data delimit an inclusive 32-bit cookie range. Consecutive completions can be coalesced, and delivery order is not a universal guarantee. The application must support ranges and validate every retired identity against its live send ledger. A poll error indication is a signal to inspect the error queue, not necessarily a failed network operation. Conversely, not every extended error is a zero-copy completion.

| Record | Contract |
| --- | --- |
| Socket identity | One connection generation, including its dedicated send cookie ledger |
| Submission | Buffer generation, exact accepted byte range, flagged or copying mode, call result |
| Counter | One cookie for positive flagged send result, modular arithmetic |
| Completion | Matched origin/error, complete ancillary structure, inclusive cookie range, known outstanding IDs |
| Reuse | Every outstanding reference to the affected backing storage retired |
| End-to-end | Separate receiver frame/digest acknowledgement and persistence contract where required |

A completion means the kernel released its use of the sender's shared pages. It may occur before the data reaches the remote service, particularly when the kernel copies the data. It is not proof of transport delivery, completed receive framing or persistent filesystem state. Code that updates the service's accepted checkpoint manifest on sender completion can publish incomplete work. A receiver must independently validate its declared length, generation, digest and any required durability action.

```text
capture generation A    send flagged prefix -> cookie c
         |                        |
      immutable                   +--- remainder handled separately
         |                   socket error queue
         +<---- matched completion [c..c] -> release reference
                           |
                    copy fallback? record
                           |
peer: framed generation A -> digest/length -> durable commit if required
                    ^ independent acceptance boundary
```

If multiple outstanding send invocations reference the same pool allocation, retire its individual references and release only when the last reference is complete. A separate connection generation and bounded outstanding request window prevent confusion around 32-bit wrap. Do not reinitialize a ledger merely because a different application iteration began. If the socket is shared across producers, one owner must serialize ledger assignment relative to flagged calls. If accounting escapes the designated owner, treat the mapping as unqualified.

## Run a native loopback and modular queue fixture

The fixture tests two layers. A four-entry modeled roster uses values near wrap and an out-of-order completion. It rejects a duplicate and a deliberately oversized modular range. The cap of 64 cookies in the model is a local design guard chosen to keep the fixture bounded; it is not the kernel's range limit, and real implementations must ensure their own accepted window and batching policy can reconcile the notifications they produce.

The second part performs one actual IPv4 loopback connection on an ephemeral local port, sends a bounded 65,536-byte input with the flagged system call, reads its exact accepted prefix, polls the error queue with a four-second limit, and verifies the returned zero-copy notification identifies cookie zero. The constants not exposed in the local Python socket module are taken from the v6.12 [asm-generic socket header](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/uapi/asm-generic/socket.h), [kernel socket flags](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/linux/socket.h), [IPv4 UAPI](https://raw.githubusercontent.com/torvalds/linux/v6.12/include/uapi/linux/in.h) and error-queue definitions. This minimal probe is Linux-specific; verify constants and structure layout for the target architecture. It checks exactly one send on a dedicated socket, not arbitrary concurrent send/notification parsing.

Save as zcopy_ledger.py. Run in an isolated local test environment; no remote network address or cluster data is needed. The terminal output is from an actual local standard-library Python execution. The fixture deliberately does not make a claim about the copied flag on all platforms; this run received a true value.

```python
# Modular interval retirement over a bounded outstanding roster.
MASK = 2**32-1
def retire(outstanding, low, high):
    if low not in range(MASK+1) or high not in range(MASK+1):
        raise ValueError("invalid 32-bit cookie")
    distance = (high-low) & MASK
    if distance >= 64:  # test contract cap; do not iterate a giant range
        raise ValueError("unbounded completion")
    ids = [(low+i)&MASK for i in range(distance+1)]
    if any(i not in outstanding for i in ids):
        raise ValueError("unknown or duplicate completion")
    for i in ids:
        del outstanding[i]
    return ids

live={0xfffffffe:"A",0xffffffff:"B",0:"C",1:"D"}
assert retire(live,0,0)==[0]              # out-of-order completion
assert retire(live,0xfffffffe,0xffffffff)==[0xfffffffe,0xffffffff]
print("modeled modular pending:", sorted(live))
try:
    retire(live,0,0)
except ValueError:
    print("duplicate completion: HOLD")
else:
    raise AssertionError("accepted duplicate")
try:
    retire(live,1,0)
except ValueError:
    print("oversized completion: HOLD")
else:
    raise AssertionError("accepted oversized")
assert retire(live,1,1)==[1] and not live
print("modeled roster fully retired")
import socket, struct, select
if not hasattr(socket, "MSG_ERRQUEUE"):
    raise RuntimeError("Linux error queue required")
SO_ZEROCOPY, MSG_ZEROCOPY = 60, 0x04000000
IP_RECVERR, ORIGIN_ZEROCOPY = 11, 5
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listen:
    listen.bind(("127.0.0.1", 0))
    listen.listen(1)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tx:
        tx.settimeout(4)
        tx.connect(listen.getsockname())
        peer, _ = listen.accept()
        with peer:
            peer.settimeout(4)
            tx.setsockopt(socket.SOL_SOCKET, SO_ZEROCOPY, 1)
            payload = b"Q"*65536
            n = tx.send(payload, MSG_ZEROCOPY)
            if n <= 0: raise RuntimeError("nothing queued")
            got = bytearray()
            while len(got) < n:
                d = peer.recv(min(n-len(got),65536))
                if not d: raise RuntimeError("unexpected EOF")
                got.extend(d)
            assert got == payload[:n]
            poll = select.poll(); poll.register(tx,0)
            assert poll.poll(4000), "no notification"
            _, anc, flags, _ = tx.recvmsg(1,256,socket.MSG_ERRQUEUE)
            assert not (flags & socket.MSG_CTRUNC)
            rows = []
            for level, typ, data in anc:
                if level == socket.SOL_IP and typ == IP_RECVERR:
                    assert len(data)>=16
                    errno, origin, etype, code, pad, low, high = struct.unpack_from("=IBBBBII",data)
                    if origin == ORIGIN_ZEROCOPY and errno == 0:
                        rows.append((low, high, code))
            assert len(rows)==1 and rows[0][:2] == (0,0), rows
            print("native IPv4 loopback: one successful flagged send, expected ID 0 retired")
            print("receiver bytes match accepted prefix")
            print("notification copied flag:",bool(rows[0][2] & 1))
```

```console
$ python zcopy_ledger.py
modeled modular pending: [1]
duplicate completion: HOLD
oversized completion: HOLD
modeled roster fully retired
native IPv4 loopback: one successful flagged send, expected ID 0 retired
receiver bytes match accepted prefix
notification copied flag: True
```

The native readback establishes a socket-level behavior on the local runtime. The kernel documentation explains why loopback does not demonstrate transport copy avoidance: local delivery can require conversion to private data, and the loopback device is not a target physical NIC. The copied flag therefore does not imply test failure; it identifies the difference between a valid buffer retirement and a successful physical zero-copy optimization. A failure to enable the option, a timeout or absence of the expected control notification must hold native qualification. Do not interpret a rejected socket option as successful fallback to the requested API. Keep any held buffer immutable until the application can establish its actual lifetime, or terminate this disposable process and let the OS own teardown.

## Test the real data path before changing architecture

Use a dedicated pair of hosts and approved short nonproduction allocation with a small known dataset. Capture the exact kernel build, socket implementation, network path, effective NIC driver/firmware, MTU, offload state, memory limits and protocol framing. The following are proposed read-only observations from that target environment; they were not executed on a fabric in this run. Record all failures and privileges required without changing global limits.

```bash
uname -r
ulimit -l
ip -details link show
ss -tin
```

For a service's real data transfers, use a proven bounded receiver and positive generation-specific digest validation. Compare normal copying sends with flagged sends in disjoint, identical workload trials. Hold framing, payload distribution, connection count, memory placement, CPU affinity, NIC and congestion state fixed. Vary buffer size and admission window systematically; report CPU time, peak outstanding bytes, completion delay and application-confirmed valid throughput separately. Include failed submissions and repeated partial sends in accounting. Track copied notifications as such; a coalesced notification may cover multiple calls, so do not equate notification count to bytes copied or avoided. Record how the implementation interprets the code rather than infer device copy counters from it. Report notification handling overhead and locked-memory pressure as part of the cost. The kernel documentation notes that ENOBUFS can arise from socket option-memory or locked-page limits. If an attempted flagged send fails, it did not create a successful-send cookie. Do not grant broadly higher memory locks merely to make an admission gate pass.

Keep a separate validation path for application-level frame completion; [TCP checkpoint frame integrity admission](/writing/hpc-tcp-checkpoint-frame-integrity-admission/) provides that independent contract. If a sender process uses a pool of slabs, ensure each outstanding record points to the actual backing allocation and does not merely track a Python object ID or recycled application index. Repeated sends and reconnects should have their own socket-generation evidence, and the collector must handle genuine network errors in addition to completion notifications.

Reject the new path if the kernel's acknowledgements cannot be reconciled to the successful-call roster, if memory can be reused early, if byte validation fails, or if throughput gain disappears when CPU, memory and accepted work are counted consistently. A single native loopback completion is a prerequisite example, not proof that the target service meets these gates. Roll back by stopping new flagged submissions, allowing already submitted buffers to retire under the established ledger or ending the failed test, then select the previously validated copying path for a fresh run. Do not overwrite live shared memory merely because the next submission will use copying. See [TCP storage receive-queue backpressure](/writing/hpc-tcp-storage-receive-queue-backpressure/) for the receiver-side constraint; sender copy avoidance does not remove receiver bottlenecks.
