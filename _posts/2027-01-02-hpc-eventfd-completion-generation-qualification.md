---
layout: post
title: Qualify eventfd wakeups against HPC completion generations
seo_title: 'Linux eventfd for HPC: Completion Counters and Generation Gates'
description: Test aggregate and semaphore eventfd reads, then validate logical workload completion independently of notification count.
summary: Executed Linux counter tests and a synthetic generation ledger show why three wakeup units do not establish three unique current-generation worker completions.
date: "2027-01-02T03:31:25-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-eventfd-completion-generation-qualification/
tags: [HPC, Linux, eventfd, Completion, Worker lifecycle, Acceptance]
content_type: Technical guide
domain: HPC node-local completion and host coordination
reference_topics: [os-kernel, parallel-programming, reliability, benchmarking]
---

A host-side coordinator may use an eventfd to wake when accelerator workers finish preparing a local checkpoint, when CPU preprocessing produces data, or when subprocesses complete a stage of a scientific pipeline. The descriptor is attractive because it can participate in the same polling loop as other I/O objects. But notification readiness indicates a counter state, not a complete record of which worker finished successfully. If a coordinator increments a logical completion tally by the number returned from an eventfd read and then admits the next generation, duplicated and stale work can be promoted as success.

The distinction is significant when a job retries a shard, replaces a worker or runs concurrent generations. An old worker can retain its descriptor or an asynchronous wakeup can arrive after the coordinator replaced the allocation attempt. A new generation can receive several valid notification units and still have a missing result. Separating the wakeup mechanism from the admission ledger prevents this category of correctness fault. It also lets performance engineers evaluate event coalescing without confusing notification rate with useful completed work.

The [Linux man-pages 6.20 eventfd(2) manual](https://man7.org/linux/man-pages/man2/eventfd.2.html) describes a kernel object containing an unsigned 64-bit counter. Writes add a supplied value, subject to the documented maximum and blocking or EAGAIN behavior. Reads using the default mode return the counter's accumulated value and reset it to zero if nonzero. With EFD_SEMAPHORE, a successful read returns one and reduces the counter by one. A counter that remains nonzero can be readable after a prior read. The same documentation describes readiness through poll, select and epoll. None of these interfaces record a workload's shard identity or success status.

## Build the contract around successful work

Define which work units make up the next stage, and give each a generation and attempt identity. For instance, three preprocessing workers might each produce an immutable manifest and signal the coordinator. A retry of worker A should supersede the prior attempt according to defined policy, not count as worker B. A stale generation's record should be recognized and discarded or retained for audit independently of the notification. A failed output validation can produce a wakeup while yielding no accepted work at all.

Publish the validated result through a bounded queue or generation-indexed data structure, then use the notification as a prompt to inspect it. If queue publication and notification occur in different threads or processes, specify the synchronization and ownership mechanism. The event counter alone is not a language-level memory ordering proof for an unrelated application data structure. Use the worker implementation's appropriate lock, synchronization or interprocess protocol, and establish the queue-full and producer-failure behavior. When using several writers, consider whether each notification is meant to represent a queued record, a transition from empty to nonempty, or another application-defined condition. Do not mix these conventions in the same counter.

| Observation | What it establishes |
| --- | --- |
| Readable eventfd | Counter is in a documented readable state |
| Default read yields value greater than one | Multiple notification units accumulated; not necessarily multiple writes or workers |
| Semaphore read yields one | One counter unit consumed; no result identity attached |
| Current-generation accepted result set complete | Work admission, assuming result validation and attempt policy also pass |
| Producer exits | Process lifecycle event; not proof that its workload succeeded |

The [worker pidfd completion qualification](/writing/hpc-worker-pidfd-completion-qualification/) covers a different process-lifecycle observation. A supervisor might combine process exit, eventfd readiness and per-stage records to diagnose a failure, but should retain their different meanings. Similarly, device stream events require their own execution synchronization; the [CUDA event timing generation guide](/writing/cuda-event-timing-generation-qualification/) addresses another generation-sensitive boundary.

## Executed local counter and ledger controls

Python 3.12 provides the [os.eventfd, eventfd_read and eventfd_write interfaces](https://docs.python.org/3.12/library/os.html) and [poll support](https://docs.python.org/3.12/library/select.html). These helpers are available for the documented Linux interface; other operating systems need appropriate alternatives. This fixture was run under Linux 6.18.64 and Python 3.12.16. It uses two bounded eventfd counters, nonblocking I/O and no production resources. First add notification values two and one, then observe the aggregate read and readiness transition. Next repeat three units in semaphore mode. Finally evaluate a deliberately synthetic ledger of three messages, including a duplicate current-generation worker and one old-generation worker.

The counter reads are native kernel operations; the records and generation numbers are deliberately synthetic and processed in a single Python process. They do not emulate a concurrent lock-free queue or validate cross-process synchronization. Save as completion.py.

```python
import os
import select

def ready(fd):
    poller = select.poll()
    poller.register(fd, select.POLLIN)
    return bool(poller.poll(0))

fd = os.eventfd(0, os.EFD_NONBLOCK | os.EFD_CLOEXEC)
try:
    assert not ready(fd)
    os.eventfd_write(fd, 2)
    os.eventfd_write(fd, 1)
    assert ready(fd)
    count = os.eventfd_read(fd)
    assert count == 3 and not ready(fd)
    print("aggregate wake value:", count)
    print("readable after aggregate read:", ready(fd))
finally:
    os.close(fd)

fd = os.eventfd(0, os.EFD_NONBLOCK | os.EFD_CLOEXEC |
                os.EFD_SEMAPHORE)
try:
    os.eventfd_write(fd, 3)
    reads = []
    while ready(fd):
        reads.append(os.eventfd_read(fd))
    assert reads == [1, 1, 1]
    print("semaphore reads:", reads)
finally:
    os.close(fd)

# Synthetic completion records: generation 4 expects A, B, C.
# Three messages arrived, but duplicate and stale events are not successes.
records = [(4, "A"), (4, "A"), (3, "C")]
expected = {"A", "B", "C"}
accepted = {worker for gen, worker in records
            if gen == 4 and worker in expected}
assert len(records) == count and accepted == {"A"}
print("unique current-generation completions:", sorted(accepted))
print("missing:", sorted(expected - accepted))
print("generation admitted:", accepted == expected)
```

```console
$ python completion.py
aggregate wake value: 3
readable after aggregate read: False
semaphore reads: [1, 1, 1]
unique current-generation completions: ['A']
missing: ['B', 'C']
generation admitted: False
```

The first counter returned three and became non-readable after the aggregate read. The second required three successful reads to consume its three units. In the separately modeled ledger, three records yielded only one uniquely accepted current-generation completion. The script rejects the generation because B and C are missing. The results illustrate why neither mode can be assumed to encode a worker's success. Switching from default to semaphore mode would not fix missing identity information.

## Commission a bounded coordination pathway

Begin in a local or isolated disposable allocation on the intended runtime. Record kernel, worker and runtime versions, whether the eventfd is shared across processes, and the precise notification semantics selected by the application. Obtain a fixed list of expected worker/task identities and the expected result contract. Build a tiny harmless workload where the coordinator can independently verify a result for each task. Check for distinct successful results before admitting the subsequent stage.

Exercise a sequence where all expected tasks complete correctly and notification reads coalesce. Confirm that a larger counter value does not change the result admission condition. Exercise a scheduling pattern where the consumer observes readiness while the producer publishes more work, and drain according to the application coordination contract. In an edge-triggered polling design, determine how readiness is drained and how the queue and wakeup are synchronized lest late work become stranded. No edge-triggered polling behavior was tested in the fixture; repeat this control on the actual implementation.

Test faults deliberately with a fixed bounded harness: repeat a completion record for an existing task; report completion from an earlier generation; mark one output invalid; and simulate a worker disappearing before notifying. Distinguish duplicates and retries from successful new result identities. A stale event may still wake the coordinator, but it must not finalize active work. A worker that exits can leave its expected result absent, which should trigger timeout and diagnostic handling rather than an indefinite wait. Keep result and notification counters separate in operator dashboards and acceptance logs.

For nonblocking writes, handle EAGAIN according to the authoritative counter and queue semantics rather than blindly retrying a logical task or abandoning its accepted result. The manual specifies a finite counter range; the tiny fixture intentionally never approaches this boundary. Fault testing queue limits and write error behavior should be constrained to the dedicated test process. The release decision should also distinguish notification throughput from end-to-end correctness: coalescing can reduce the number of wakeups while preserving correct completion, but that is not demonstrated performance improvement without measurements from a reproducible target workload.

## Stop condition and rollback

Reject admission if the next stage can start with a duplicate or old-generation completion substituted for an expected current result, if queue publication is not synchronized, or if a disappeared worker leaves the coordinator waiting indefinitely. Ensure that termination and retirement close or invalidate the associated descriptor references. Reused numerical file descriptors are not generation identifiers; retain explicit ownership and avoid associating a late message with a new job merely because an integer handle matches.

Disable the candidate path on the isolated cohort, stop issuing fresh work, and use the workload's validated timeout or cancellation path to retire unfinished tasks. Wait for the associated producers to finish or be retired before releasing their notification resources. Restore the previously qualified coordination implementation and validate a fresh generation with all expected identities and successful outputs. Do not clear or overwrite a shared event counter as a blanket recovery action while live producers may still own the work. Record the positive and negative tests, the observed read mode and the exact implementation version. This local fixture establishes counter semantics and ledger logic only, not scheduler overhead, accelerator execution completion or distributed communication performance.

Related engineering method: [Qualify Linux pipe frame boundaries and backpressure in HPC workers](/writing/hpc-pipe-frame-backpressure-qualification/).

Related engineering method: [Qualify missed timer expirations before trusting HPC telemetry intervals](/writing/hpc-timerfd-sampler-expiration-accounting-qualification/).
