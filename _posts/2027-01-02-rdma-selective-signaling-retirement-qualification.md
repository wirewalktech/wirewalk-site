---
layout: post
title: Qualify selective signaling and send queue retirement in RDMA
seo_title: 'RDMA Selective Signaling: SQ Credits and Buffer Retirement'
description: Validate bounded send credits, partial posting and generation-safe completion before adopting unsignaled RDMA SEND requests.
summary: A synthetic send ledger and target verbs acceptance procedure separate post acceptance, provider-qualified ordered-prefix retirement and remote application acknowledgement.
date: "2027-01-02T04:35:38-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/rdma-selective-signaling-retirement-qualification/
tags: [HPC, RDMA, Verbs, Send queue, Completion, Acceptance]
content_type: Technical guide
domain: High-speed fabric send queue progress and buffer lifetime
reference_topics: [networking, parallel-programming, reliability, benchmarking]
---

Selective signaling can reduce the number of completion records that a host must process in a high-throughput RDMA application. A producer sending small control records between ranks may choose to request success completions for only a subset of operations, then account for an ordered group when its boundary operation completes. But this design changes the send-credit and memory-lifetime contract. A missing marker, incorrect interpretation of a completion, or partial post can leave the queue saturated or encourage the program to recycle a still-owned buffer.

Scope this procedure tightly: a single established reliable-connected queue pair performing non-inline SEND work requests, with a corresponding authorized receiver and bounded outstanding work. The prefix-retirement design is contingent on documented provider and operation ordering guarantees and validation on the exact target. Do not extrapolate it across QPs, different transport types, RDMA READ, atomics, fenced operations, relaxed-ordering configurations or GPU memory registration paths. A library or provider that does not establish the necessary ordering should retain explicit completion checks instead.

The upstream rdma-core verbs manuals for [ibv_create_qp](https://man7.org/linux/man-pages/man3/ibv_create_qp.3.html), [ibv_post_send](https://man7.org/linux/man-pages/man3/ibv_post_send.3.html) and [ibv_poll_cq](https://man7.org/linux/man-pages/man3/ibv_poll_cq.3.html), read from their December 2026 man-pages snapshots, document the relevant interfaces. Record the tested rdma-core distribution package version, kernel, HCA model, firmware and provider version during qualification. No hardware or verbs library was exercised for this article.

## Establish a send lifecycle before optimization

At QP creation, set sq_sig_all deliberately. When sq_sig_all is zero, a SEND can request a success completion through IBV_SEND_SIGNALED. The QP creation interface returns actual capabilities in its initialization attributes. Use the returned send queue capacity, alongside a separately bounded CQ budget; do not use an assumed vendor queue depth. During posting, a failure can identify a bad work request in a chain. An accepted prefix must be accounted as pending, while the failed request and the remaining suffix must not be recorded as posted. A successful return from posting only establishes queue acceptance, not completed execution.

Define an unambiguous outstanding work record for each accepted SEND: queue generation, QP identity, work-request identity, buffer ownership and signaling intent. QP numbers and work-request IDs may be reused by the application or resource lifecycle, so maintain generation information with the correlation record. A completion must be interpreted against the expected generation and exact work request. If a CQ is shared by several QPs, inspecting a successful completion on one is never a license to reclaim outstanding buffers on another.

The documentation restricts which completion fields are valid on a failed work completion; status, wr_id, qp_num and vendor_err are available for that diagnosis. A non-success status should enter the recovery policy instead of asserting a prefix's successful retirement. The polling return value also needs a separate check for failure. A CQ overrun makes that CQ unusable according to the polling manual; a fallback that simply continues accepting results is unsafe.

| Observation | What it establishes |
| --- | --- |
| ibv_post_send accepts a chain | Work requests accepted for processing; not remote consumption |
| Partial chain failure | Only accepted prefix enters the outstanding ledger |
| Successful signaled SEND completion | Completion of that local request; prefix retirement only under qualified ordering |
| Failed work completion or poll | Enter investigation and restrict reclamation under recovery contract |
| Application acknowledgement | Receiver has reached the defined application-level boundary |
| CQ overrun | Completion resource no longer suitable for normal progress |

The [RDMA CQ notification rearm and drain guide](/writing/rdma-cq-notification-rearm-drain-acceptance/) addresses reliable completion notification. The [memory-window generation retirement qualification](/writing/rdma-memory-window-generation-retirement-qualification/) handles a remote-access key lifetime boundary. Both are complementary; a send marker does not establish safe remote memory reuse or a new memory registration contract.

## Keep a capacity reserve

For an application qualified to retire an in-order prefix of SEND operations from a successful later signaled SEND completion on that QP, design the posting cadence so an eventual marker can always be admitted. Reserve enough queue capacity for the boundary operation, or make the last scheduled application SEND signaled. An artificial empty SEND can alter the receive protocol; do not add one unless both sides have explicitly designed and qualified its semantics.

If an application receives a partial posting error before its intended marker was accepted, the outstanding prefix remains owned by the queue. Retry only confirmed unaccepted requests under the defined protocol. Never repost the accepted prefix because an error was returned for the chain as a whole. If the error prevents admission of the intended marker, stop admitting more work and enter the documented recovery or drain path. The exact amount that can be safely posted during such a sequence is provider- and implementation-dependent; the reserve is a software invariant, not proof of resource availability after an error.

## Executed synthetic retirement ledger

The following local Python 3.12.16 fixture models an intentionally small four-slot queue. It first simulates a partial post in which the first two unsignaled operations are accepted but the signaled boundary was not. A replacement signaled operation is accepted; a completion carrying a stale generation cannot release the pending records. A successful marker retires the prefix under the model's ordering assumption. A separate group receives a failed marker and remains quarantined even when a later nominal success appears.

This script does not call libibverbs, exercise an HCA, prove transport ordering, emulate CQ capacity or demonstrate actual completions. It illustrates a control policy assuming a provider-qualified in-order retirement contract. Save as sq_ledger.py.

```python
class Ledger:
    def __init__(self, cap, qp, generation):
        self.cap, self.qp, self.generation = cap, qp, generation
        self.pending = {}
        self.next_id = 1
        self.poisoned = False

    def post(self, flags, accepted):
        if self.poisoned or len(flags) > self.cap - len(self.pending):
            raise ValueError("invalid admission")
        if sum(not f for f in flags) + len(self.pending) >= self.cap:
            raise ValueError("reserve eventual marker")
        for flag in flags[:accepted]:
            self.pending[self.next_id] = flag
            self.next_id += 1

    def complete(self, qp, generation, seq, status):
        if (qp, generation) != (self.qp, self.generation):
            return "stale"
        if self.poisoned or status != "success" or not self.pending.get(seq):
            self.poisoned = True
            return "quarantine"
        # Only for a verified in-order, single-SQ SEND retirement policy.
        self.pending = {n: flag for n, flag in self.pending.items() if n > seq}
        return "retire prefix"

l = Ledger(4, 17, 3)
l.post([False, False, True], 2)
print("partial post pending:", list(l.pending))
l.post([True], 1)
print("stale CQE:", l.complete(17, 2, 3, "success"), list(l.pending))
print("marker:", l.complete(17, 3, 3, "success"), list(l.pending))
l.post([False, True], 2)
print("failed marker:", l.complete(17, 3, 5, "error"), list(l.pending))
print("later success:", l.complete(17, 3, 5, "success"), list(l.pending))
```

```console
$ python sq_ledger.py
partial post pending: [1, 2]
stale CQE: stale [1, 2, 3]
marker: retire prefix []
failed marker: quarantine [4, 5]
later success: quarantine [4, 5]
```

The model treats each work request as still pending until admission to the retirement policy. A real owner must also track the buffer state before and after posting, deployment-specific error states and CQ record ownership, and handle CQ and send-credit progress in concurrency-safe data structures. The model deliberately quarantines rather than guessing how a failure resolves those resources. Reclaim quarantined buffers only after the documented provider recovery establishes that outstanding device access has ceased.

## Native target qualification proposal

Use two authorized isolated hosts, a disposable RDMA test program and dedicated registered buffers. Record topology and provider support, and establish the correct receiver's availability with a bounded outstanding receive count. Use a small deterministic payload identifying sender, sequence and generation. The receiver validates the exact expected sequence, bytes and identity and returns a separate application acknowledgement after checking. Do not assume a local SEND completion means the receiving application has processed a message.

First use sq_sig_all enabled and verify every required SEND completion, the expected work-request identifiers, exact payload and acknowledgement ledger. Capture returned capabilities and log posting results against accepted pending work. Then repeat the identical workload with the provider-qualified selective-signaling policy, including message size, receive budget, test interval and placement. Use a small explicit cadence and increase it only after successful repeat runs. Reconcile outstanding credits, expected markers and observed completions; the completion record reduction is only useful if accepted messages and recovery semantics stay equivalent.

Next induce a deterministic partial-post condition only using a pre-reviewed bounded test-harness injection or a provider-supported isolated test facility. The synthetic case above is sufficient for validating the software's bookkeeping path without forcing a malformed request at the HCA. Native error qualification should use a supported controlled fixture and explicitly distinguish observed provider behavior from modeled failures. Record the accepted prefix and bad request; confirm the unaccepted suffix is neither counted as pending nor accidentally acknowledged.

Test a delayed completion handling loop under a small, known-safe CQ budget. Keep posted QP and CQ requirements conservatively bounded, and stop on a deadline or when admission reserve is unavailable. Do not deliberately overrun a production CQ or disrupt a shared fabric. Confirm that outstanding buffers remain unavailable for reuse while their retirement is unproven. Exercise wrong-generation and unknown-identity completion records in a local harness independent of the provider; they should not release arbitrary buffers. For native errors, stop posting and follow the provider's documented completion drain or QP teardown procedure, retaining all affected buffers until safe recovery is established.

## Interpret gains and roll back safely

Collect polling CPU time, completion counts per accepted message, outstanding-credit high-water mark, acknowledgement latency, accepted payload throughput and error outcomes. Compare equal workload and payload counts with matched CPU affinity. The cadence that reduces polling load may defer availability of send buffers or increase tail latency; a throughput-only comparison could miss that degradation. Report no inferred performance difference from the Python model.

A procurement or deployment gate should require documented ordering, a passing all-signaled baseline, consistent selective-signaling payload and acknowledgement correctness, a demonstrably bounded queue policy including partial posts, and reproducible target recovery behavior. If any condition fails, preserve the evidence and return to the known all-signaled design through a fresh qualified test QP after the prior QP has reached its documented safe teardown state. Do not flip policy on an active unknown queue or deregister memory based on a predicted marker. Test cleanup removes only the owned test QPs, completion resources and buffers in the appropriate provider-defined order. These distinctions allow a real reduction in processing overhead to be considered without paying for it in ambiguous buffer ownership.
