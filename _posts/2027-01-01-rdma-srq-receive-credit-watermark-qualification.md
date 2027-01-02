---
layout: post
title: "Qualify shared RDMA receive credits before scaling connections"
seo_title: "RDMA Shared Receive Queue: SRQ Credit and Watermark Qualification"
description: "Validate receive buffer ownership, one-shot SRQ low watermark handling, partial posting and burst headroom before scaling shared HPC receive queues."
summary: "A small executed state oracle exposes credit double counting and missed rearming while a staging matrix separates receive exhaustion from fabric congestion."
date: "2027-01-01T22:36:16-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/rdma-srq-receive-credit-watermark-qualification/
tags: [HPC, RDMA, InfiniBand, RoCE, Libibverbs, Shared Receive Queue, Reliability]
content_type: Technical guide
domain: High-speed networking
reference_topics: [networking, parallel-programming, reliability, observability, benchmarking]
---

A process receiving small control messages from hundreds of peers may allocate more receive buffers than needed when each peer has its own deep queue. Sharing a receive work queue can reduce that allocation cost, but it turns the separate per-peer budgets into a contested pool. A fast peer can use many of the posted receives while a different peer tries to make progress. If the replenishment loop falls behind, transport errors or completion delays can appear even when the physical fabric has no faults.

The engineering question is whether the application can maintain receive credit headroom under the intended concurrent traffic, not whether an SRQ object can be created on a node. This guide uses the ordinary libibverbs shared receive queue (SRQ) interface described by the Debian trixie libibverbs 56.1-1 manuals for [creating an SRQ](https://manpages.debian.org/trixie/libibverbs-dev/ibv_create_srq.3.en.html), [posting receives](https://manpages.debian.org/trixie/libibverbs-dev/ibv_post_srq_recv.3.en.html), [modifying limits](https://manpages.debian.org/trixie/libibverbs-dev/ibv_modify_srq.3.en.html), [querying attributes](https://manpages.debian.org/trixie/libibverbs-dev/ibv_query_srq.3.en.html) and [asynchronous events](https://manpages.debian.org/trixie/libibverbs-dev/ibv_get_async_event.3.en.html). The executed host-side Python fixture is an independent state and sizing oracle. It is not a provider simulator, a connection benchmark or a claim about any installed adapter.

## Keep resource capacity, credits and payload ownership separate

The creation interface requests a maximum number of outstanding work requests and a maximum number of scatter/gather entries per receive work request. The actual creation result can accommodate more than the requested minimum; record the updated attributes reported by the API. Device-specific capabilities matter. Do not copy another node's supported values into a provisioning assumption, and do not expect all adapters to support resizing an existing SRQ. Establish a tested upper bound that includes the provider, queue-pair usage, registration cost, application buffers and pressure from other job allocations.

A receive slot in this discussion means one valid posted receive work request with the matching registered buffers, not a byte counter derived from the nominal fabric rate. An SRQ shared by queue pairs is not inherently fair between their traffic flows. A message that uses one receive request may span multiple scatter/gather elements. Large data movement performed through different RDMA operations can have different receive-completion requirements, so choose the actual opcode/message mix before sizing the pool. Do not estimate receive counts from a gigabytes-per-second chart without knowing which operations consume receives.

Maintain three related records for a bounded application test:

| Record | Required evidence | Failure it catches |
| --- | --- | --- |
| Physical capacity | Created SRQ identity, returned max work requests, supported SGE count, actual allocated buffers and registered extent | Impossible request or excessive memory reservation |
| Posted receive ownership | Unique work-request identity and generation, post-return status, reconciliation after each completion | Duplicate buffer reuse or counterfeit credits |
| Replenishment progress | Watermark arm generation, SRQ event acknowledgment, count of successfully accepted replacement requests | A replenishment thread stalled or silently disarmed |

A local software ledger of accepted posts minus harvested receives is not a continuously exact measurement of provider occupancy: a receive may already have been consumed while its completion remains unread. Treat the ledger as an ownership record and the latency between consumption and processing as part of the operating margin. Do not use the apparent count alone as a promise to traffic producers. The application must protect any registered memory associated with pending work from reuse and release. A received payload should be validated and its consumer ownership settled before that same buffer is made available to a new incoming message.

## Treat a low-watermark notification as an advisory control event

The modify API describes setting the SRQ limit with the IBV_SRQ_LIMIT mask to request a low-watermark event. When the queued request count falls below that threshold, the notification is a one-time signal until the application arms it again. The query API describes zero as the disarmed limit state; it returns attributes, not instantaneous receive depth. Therefore a query showing the configured maximum does not certify that the queue currently has that number of receives available. A low-watermark event is not an application receive completion either.

The event is retrieved and acknowledged using the device asynchronous-event APIs. Identify the returned object's type and identity, distinguish a limit notification from an SRQ error, and acknowledge every retrieved event according to that API. Do not mix these acknowledgments with completion-channel acknowledgments. An SRQ error requires a recovery decision under the transport's documented error contract; treating it as a successful receive and blindly posting replacements is unsafe. During teardown, outstanding retrieved affiliated events can delay object destruction until acknowledged.

When a linked set of receive work requests is posted, a failure can identify the first failing request; the preceding requests may already have been accepted. Inspect the return and failing pointer and account for the accepted prefix. Retrying the entire list can attempt to post the successful prefix twice. Stop and reconcile if the implementation cannot determine ownership reliably. After processing the replenishment work, check the result of rearming and reassess headroom; a real implementation must define its concurrent completion/repost/arm behavior rather than assuming every low-watermark transition will be delivered while the program is disarmed.

## Execute a small state and burst-budget oracle

This fixture models an armed queue, decreases its count upon artificial consume transitions, and records the accepted prefix of a synthetic partial post. It intentionally assumes all state modifications are serialized and the artificial consumption identifiers are unique. Actual hardware scheduling and delayed receive completions are outside its scope. It also checks a synthetic admission requirement: seven receive-consuming messages can arrive before replenishment, with two additional requests reserved as a margin. These numbers are deliberately manufactured to exercise a decision; they are not recommended SRQ sizes.

Save as srq_budget.py:

```python
from dataclasses import dataclass

@dataclass
class Pool:
    capacity: int
    posted: set[str]
    armed_limit: int = 0
    events: int = 0

    def arm(self, limit):
        assert 0 < limit < len(self.posted) <= self.capacity
        self.armed_limit = limit

    def consume(self, ids):
        assert len(set(ids)) == len(ids) and set(ids) <= self.posted
        self.posted.difference_update(ids)
        if self.armed_limit and len(self.posted) < self.armed_limit:
            self.events += 1
            self.armed_limit = 0

    def post_prefix(self, candidates, first_bad):
        # Fixture assumes the post stops at first_bad.
        accepted = candidates[:first_bad]
        assert len(accepted) == len(set(accepted))
        assert not (self.posted & set(accepted))
        assert len(self.posted) + len(accepted) <= self.capacity
        self.posted.update(accepted)
        return candidates[first_bad:]

pool = Pool(8, set("abcdef"))
pool.arm(4)
pool.consume("ab")
assert pool.events == 0
print("exactly at limit: events=0")
pool.consume("c")
assert pool.events == 1 and pool.armed_limit == 0
print("below limit: events=1, armed=False")
pool.consume("d")
assert pool.events == 1
unposted = pool.post_prefix(list("abc"), 2)
assert unposted == ["c"] and len(pool.posted) == 4
print("partial post: 2 accepted, 1 unposted")
pool.post_prefix(unposted, 1)
pool.arm(4)
pool.consume("ef")
assert pool.events == 2 and len(pool.posted) == 3
print("refill and rearm: second event, 3 available in model")
# Reservation budget: synthetic inputs, no measured workload.
arrival_bound = 7
response_margin = 2
need = arrival_bound + response_margin
assert need == 9
print(f"burst budget: need={need}, target=8 accepted={8 >= need}")
```

Actual local run, January 1, 2027:

```console
$ python --version; python srq_budget.py
Python 3.12.16
exactly at limit: events=0
below limit: events=1, armed=False
partial post: 2 accepted, 1 unposted
refill and rearm: second event, 3 available in model
burst budget: need=9, target=8 accepted=False
```

The test demonstrates that a threshold equality is not the below-limit crossing, that an event is not a recurring wakeup while disarmed, and that an accepted post prefix must not be posted again. Refilling to five before rearming a limit of four provides an explicit state boundary in this serialized model. A real asynchronous provider cannot be reduced to these sets; the implementation still needs a race-safe ownership state machine and a bounded progress policy when event processing is delayed. The final decision is purely arithmetic: a hypothetical eight-credit target cannot satisfy the selected nine-credit requirement.

## Stage the actual provider test without touching production traffic

Use two approved isolated endpoints and a private test protection domain; choose bounded queue pairs and pre-register only small fixed buffers. The fixture above does not need hardware, but the following proposed staging procedure does. Run it from an approved nonproduction allocation with enough locked memory and known device identities; do not change adapter settings, link controls, or global receive limits merely to force a passing result.

Begin with a minimal known-answer exchange using a separate sender and receiver ledger. Assign unique payload sequences and work-request identifiers. For every supported operation, require the appropriate successful status and payload integrity before releasing the consumer's buffer. Determine the connection-to-SRQ association explicitly using the transport's creation logic. Change one variable at a time between the baseline (separate receive queues) and candidate (shared pool) while holding endpoint, payload mix and progress engine configuration constant.

Then impose a bounded concurrency schedule using several peers and distinct message keys. Record queue capacity and accepted post count, time and identity for every observed completion, outstanding buffer ownership, event counts, successful rearm calls and failure status. Use a local monotonic time base per endpoint for response delays; do not subtract clocks on different nodes without synchronization evidence. Exercise a delay in the application’s replenishment consumer within a documented safety cap, while keeping offered receive-consuming traffic bounded. This tests queue headroom and recovery without flooding a shared network. Never manually induce a provider overflow as a routine production procedure.

The acceptance budget is specific to measured staging traffic. If the maximum bounded count of receives consumed during a replenishment response interval is B, allow at least B plus explicitly justified uncertainty and reserved-control headroom, with separately measured burst aggregation across active senders. Use the worst relevant interval and repeat for multiple peer mixes instead of deriving B from the average offered load. Count buffer ownership lag and completion-processing backlog; if that unavailable capacity already occurs before the tested response interval, add it independently rather than counting the same interval twice.

Compare memory footprint, completed correct messages, completion tails, failed posts, receive-credit stalls and control-message completion separately. A lower footprint with longer control-message tails or systematic peer starvation is not an accepted scalability improvement. If a bounded test reveals ambiguous ownership, reject the candidate rather than increasing queue depth and obscuring the defect. Any throughput measurement should report payload size, operation mix, provider versions, queue-pair count, host CPU placement, shared pool configuration and peer workloads alongside the baseline.

Rollback is process-local: stop producing new test work, reconcile completed and outstanding receives using the application’s termination contract, retire the asynchronous events, and release queue pairs and SRQ only when ownership allows. Re-run a fresh process with the previous queue architecture rather than mutating live MPI or serving traffic. This is a test of finite receive-resource accounting and progress, not a certification that a particular adapter or workflow is free from congestion.

Continue with [RDMA completion notification ordering](/writing/rdma-cq-notification-rearm-drain-acceptance/), [RDMA asynchronous event recovery qualification](/writing/hpc-rdma-async-event-recovery-qualification/), and [RDMA object quota admission](/writing/hpc-rdma-object-quota-admission/).
