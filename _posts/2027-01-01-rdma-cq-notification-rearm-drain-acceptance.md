---
layout: post
title: "Qualify RDMA completion-channel rearming before accepting event-driven progress"
seo_title: "RDMA CQ Notifications: Rearm, Drain and Work Completion Validation"
description: "Verify one-shot verbs completion notifications, rearm-before-drain ordering, event acknowledgments and actual work-completion correctness before adopting event-driven RDMA polling."
summary: "A small synthetic interleaving test exposes a missed-wakeup design and demonstrates why an extra event can legitimately arrive for an already drained completion queue."
date: "2027-01-01T21:31:39-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/rdma-cq-notification-rearm-drain-acceptance/
tags: [HPC, RDMA, InfiniBand, RoCE, Libibverbs, Completion Queue, Reliability, MPI]
content_type: Technical guide
domain: High-speed networking
reference_topics: [networking, parallel-programming, reliability, observability, benchmarking]
---

An RDMA transport that uses event-driven completion handling to reduce idle CPU usage can hang when its event-consumer logic accidentally leaves a completed operation waiting in a completion queue. The fabric may still be healthy, the queue pair may be established, and the peer may have sent the expected data. The local progress engine simply went to sleep without arranging to observe the relevant completion.

Receipt of a completion notification is also not the same thing as processing a completed work request. Under a valid event sequence there can be an event but no remaining completion entry when the consumer subsequently polls. Counting notifications as successfully completed messages can therefore make an acceptance report inaccurate in both directions.

This guide targets a simple single-owner libibverbs completion queue (CQ) with a completion channel, rather than a full application or transport-stack rewrite. The primary sources are [libibverbs 56.1-1 ibv_req_notify_cq](https://manpages.debian.org/trixie/libibverbs-dev/ibv_req_notify_cq.3.en.html), [ibv_get_cq_event and ibv_ack_cq_events](https://manpages.debian.org/trixie/libibverbs-dev/ibv_get_cq_event.3.en.html) and [ibv_poll_cq](https://manpages.debian.org/trixie/libibverbs-dev/ibv_poll_cq.3.en.html). An original arithmetic/state fixture was executed locally; no RDMA adapter, hardware event channel, transport throughput or MPI application was exercised.

## Maintain three separate ledgers

The work-request ledger records the operations that actually require completion processing, their identifiers and expected result. The work-completion ledger records entries removed by polling the CQ, including status and the valid fields required by the operation. The event ledger records notifications obtained through the completion channel and the acknowledgments that retire those events. These ledgers are related through transport progress but not through a one-event-per-work-request correspondence.

The notification request is one shot: each successful call arranges at most one event for a qualifying new CQ entry. With a zero solicited_only argument, any newly added completion can trigger the notification; with a nonzero argument, only the defined solicited cases qualify. In particular, a successful send completion is not a solicited completion under the described rule. Selecting solicited-only notification without separately accounting for non-notifying work can stall a progress design that expects all completions to wake it. This article uses the zero argument and does not try to qualify a different wakeup mechanism.

Each successfully retrieved event requires acknowledgment on the returned CQ; do not acknowledge according to how many work completions were polled. Their counts can differ. The manual notes that destroying a CQ waits for outstanding event acknowledgments. A blocked destroy call can therefore reflect an event-lifecycle error, not necessarily an inaccessible adapter.

## Rearm before draining the queue

The documented example arms notifications before work can produce the first completion. After receiving and acknowledging an event, it requests the next notification and then drains the CQ. The relative order matters: draining first and only rearming afterward can leave a window where a new completion is added before another notification is requested. Because the request concerns new entries, a consumer should not assume the existing queued entry will wake it.

Conversely, when a new completion arrives after rearm but before the drain finishes, the queued notification can remain pending even if the drain already removes the corresponding CQ entry. The manual explicitly discusses this legitimate extra-event case. A correct consumer acknowledges the retrieved event and handles the empty drain without inventing a work completion, without treating the event as a hardware failure, and without forgetting to rearm.

| Event-loop phase | Evidence required |
| --- | --- |
| Initialization | Arm the intended CQ successfully before producers can generate affected completions. |
| Receive | Check event-return status and identify the CQ returned by the channel. |
| Acknowledge and rearm | Retire the received event on the proper CQ and request the next notification, checking the return. |
| Drain | Poll until no entries remain; process every returned entry, including negative polling results and unsuccessful completions. |
| Wait or teardown | Preserve ordering and ownership; reconcile outstanding work and event acknowledgments before destroying resources. |

This is the documented ordering for a straightforward one-owner loop. A shared channel can deliver events for multiple CQs; ownership and acknowledgment must follow the returned object. A high-traffic multi-CQ implementation also needs fairness and bounded progress, independent ownership rules and error-handling transitions. Do not truncate a drain and sleep simply to impose a budget when unhandled entries remain; a budgeted design needs its own explicit rescheduling mechanism.

## Reproduce the interleaving as a host-side state test

The following small Python model represents a disarmed or armed queue and synthetic work IDs. It makes the rule explicit that a qualifying new arrival creates an event only when armed and then disarms that notification. The incorrect path drains an earlier completion before rearming, allowing a new work completion to arrive in the gap. The correct path rearms before draining and handles an extra event with an empty queue, as well as an arrival after draining. It is an intentionally narrow interleaving oracle, not a simulation of actual hardware timing, queue overruns or concurrent provider internals.

Save as cq-notify-model.py and run locally. No hardware or elevated privileges are required.

```python
from collections import deque

class Model:
    def __init__(self):
        self.armed = False
        self.cq = deque()
        self.events = self.gets = self.acks = 0
        self.completed = []
    def arm(self):
        self.armed = True
    def arrive(self, wr_id):
        self.cq.append(wr_id)
        if self.armed:
            self.events += 1
            self.armed = False
    def get_ack(self):
        assert self.events > 0
        self.events -= 1
        self.gets += 1
        self.acks += 1
    def drain(self):
        before = len(self.cq)
        while self.cq:
            self.completed.append(self.cq.popleft())
        return before

def start():
    m = Model()
    m.arm()
    m.arrive(10)
    m.get_ack()
    return m

wrong = start()
wrong.drain()
wrong.arrive(11)  # interleaving after drain, before re-arm
wrong.arm()
assert list(wrong.cq) == [11] and wrong.events == 0
print("drain-before-arm: stranded CQE=11 pending_events=0")

right = start()
right.arm()
right.arrive(11)  # arrival between re-arm and drain
assert right.drain() == 2
assert right.completed == [10, 11]
assert right.events == 1
right.get_ack()
right.arm()
assert right.drain() == 0  # extra event, no remaining CQE
assert right.gets == right.acks == 2
assert right.events == len(right.cq) == 0
print("rearm-before-drain: completed=[10, 11], gets=2, acks=2")
print("extra event: empty drain handled without inventing CQE")

late = start()
late.arm()
assert late.drain() == 1
late.arrive(12)  # arrival after drain
assert late.events == 1
late.get_ack()
late.arm()
assert late.drain() == 1 and late.completed == [10, 12]
assert late.gets == late.acks == 2
print("arrival after drain: next event delivered, both IDs complete")
```

Actual local execution January 1, 2027:

```console
$ python --version; python cq-notify-model.py
Python 3.12.16
drain-before-arm: stranded CQE=11 pending_events=0
rearm-before-drain: completed=[10, 11], gets=2, acks=2
extra event: empty drain handled without inventing CQE
arrival after drain: next event delivered, both IDs complete
```

In the incorrect modeled trace, ID 11 remains in the queue without a corresponding pending notification. In the correct trace, both IDs complete; a pending extra event is received and acknowledged after the drain, and no spurious ID is counted. The third trace checks arrival after a drained queue. These are synthetic assertions about the modeled design, not measured missed events in a NIC.

## Qualify the actual hardware and application boundary

Use an isolated approved two-endpoint staging allocation, the matching rdma-core and provider versions, and a supported known-answer RDMA workload. Begin with a small fixed set of explicitly signaled work requests including distinct application-controlled contents or identifiers; ensure the legitimate completion contract accounts for receive and signaled send operations. Not every posted work request in every transport produces its own successful CQ entry. If the actual stack uses selective signaling or other batching semantics, define its expected completions before comparing counts.

Instrument the event path to record successful gets, acknowledgments, the associated CQ identity, and rearm result, then separately record polled completions and their status. For a completion with status other than success, the libibverbs manual limits which fields can be interpreted; in this version use wr_id, status, qp_num and vendor_err for the unsuccessful record rather than assuming byte_len is meaningful. A negative poll return is an error; zero is an empty poll, not an error. A CQ overrun can generate the asynchronous CQ error event and render the CQ unusable. Keep that recovery path distinct from normal completion-channel notifications.

Compare a supported busy-polling or incumbent path to the correctly armed event-driven path using the same message sizes, work-request sequence and data checks. Run a lightly loaded burst with an intentional producer pause, an approved sustained bounded burst, and the intended mixed load. Ensure every expected work completes or follows its explicit abort/error policy and that the application receives valid data. Check separately the cancellation and supported shutdown path so that no event remains unacknowledged. Never knowingly overrun a real CQ or introduce a missing wakeup to a live workload to reproduce the model.

Collect completed-work latency and CPU use, including time spent waiting, polling and handling real events. A lower idle CPU metric does not matter if timed-out requests and repeated retries grow. Treat event counts as diagnostics, not bandwidth or completed-work counts. A count mismatch, unsupported notification behavior, or failed data verification should hold admission; return to the previously validated progress path in a fresh supported test process and repeat the reference. Event-driven progress is accepted only when it preserves the actual application's completion contract.

Primary references: [rdma-core 56.1-1 notification](https://manpages.debian.org/trixie/libibverbs-dev/ibv_req_notify_cq.3.en.html), [event get/ack](https://manpages.debian.org/trixie/libibverbs-dev/ibv_get_cq_event.3.en.html), and [completion poll](https://manpages.debian.org/trixie/libibverbs-dev/ibv_poll_cq.3.en.html), reviewed January 1, 2027.

Read next: [RDMA asynchronous event recovery](/writing/hpc-rdma-async-event-recovery-qualification/), [RDMA object quota admission](/writing/hpc-rdma-object-quota-admission/), [bounded MPI request window](/writing/bounded-mpi-request-window/).

Related engineering method: [Qualify shared RDMA receive credits before scaling connections](/writing/rdma-srq-receive-credit-watermark-qualification/).

Related engineering method: [Qualify selective signaling and send queue retirement in RDMA](/writing/rdma-selective-signaling-retirement-qualification/).
