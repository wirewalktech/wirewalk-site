---
layout: post
title: "Qualify CUDA event timing against work and generation boundaries"
seo_title: "CUDA Event Timing: Completion and Generation Qualification"
description: "Validate CUDA event timing, marker reuse, asynchronous stream dependencies and interference before accepting accelerator latency or throughput results."
summary: "Separate event generation, correct completed work and device versus host timing; reproduce the timing ledger locally and qualify a bounded accelerator test."
date: "2027-01-02T00:33:24-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cuda-event-timing-generation-qualification/
tags: [CUDA, GPU, Events, Benchmarking, Performance, Reliability]
content_type: Technical guide
domain: GPU and accelerator systems
reference_topics: [accelerators, parallel-programming, benchmarking, reliability]
---

An accelerator kernel can appear to get faster when the only thing that changed is the timing boundary. A worker may return from its host dispatch without completing device work, a pooled event can have been recorded for a subsequent job, or an apparently isolated kernel interval can include competing operations. Those are different defects: a host measurement can stop early, a reused handle can associate the wrong work with the result, and a valid device timestamp interval can include real interference. A benchmark acceptance gate should distinguish all three rather than declaring a target latency met after a single elapsed-time call.

The [CUDA 12.8.1 Runtime API event reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__EVENT.html) describes recording, querying, synchronization and elapsed-time behavior; the [same release's stream reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__STREAM.html) describes stream dependencies. Use those semantics for the proposed single-device test below. The executed Python fixture is an independent marker-ledger model, not CUDA runtime execution, and its ticks are dimensionless.

## Decide what elapsed time means

A CUDA event recorded in a stream captures the work submitted there up to its record call. Its completion says something about that captured work, not about every future operation in that stream or all work on the device. Recording into the same event again replaces the captured state. A stream wait uses the event state as it existed when the wait call was submitted; re-recording later does not retarget a previously submitted wait. This difference matters in an asynchronous service that returns events to a shared pool. Merely recording an event twice is legal; attributing the new result to an old sample is a measurement bug.

A recorded-and-complete timing event is not interchangeable with a fresh handle. Before its first record call, a valid event can query as complete because no work has been captured. An event created with timing disabled can be appropriate for dependency management but cannot supply a valid elapsed-time pair. Treat readiness and timestamp validity as separate fields.

The same-stream event interval is not necessarily an isolated kernel service time. NVIDIA warns that asynchronously recorded events in a non-null stream can bracket other operations on the device, even when the marker pair was submitted on a single stream. In a quiet exclusive run that interval can represent execution plus the relevant stream gaps. Under a realistic mixed workload it can include contention. Neither result is intrinsically wrong if the boundary is disclosed. Never divide a reported elapsed time by a theoretical work count without validating that the operations inside the markers are the operations being credited.

| Measurement | Meaning | Not established |
|---|---|---|
| Host enqueue | CPU time to submit operations, not wait for them | Device completion |
| Same-device stream events | Time between GPU markers under actual conditions | Pure isolated kernel latency |
| Host dispatch-to-validated result | Application-visible completion plus whatever transfers and validation are inside the window | Device-only latency |
| Repeated valid completions / fixed whole-run duration | Useful throughput at that concurrency | Individual request latency |
| Event query alone before first record | No captured outstanding work | Whether any target operation ran |

Do not subtract an event timestamp from a host wall-clock value. They are different clock domains. For host interval measurement, use a monotonic time source, not an adjustable civil-time timestamp. A multi-GPU result needs each rank/device to measure its own valid interval, with a separate coordinated end-to-end measurement. Do not use events from different devices as a single elapsed-time pair.

## Validate the marker ledger with a CPU model

Save this as `cuda_event.py`. The script provides deliberately invented tick values and an application-level generation gate. The first sample spans five ticks; the second includes an extra scheduling delay and spans eight. Re-recording demonstrates why an existing wait snapshot and the event's current recorded state cannot be conflated.

```python
# Independent integer-time interval model, not CUDA.
class Marker:
    def __init__(self, timing=True):
        self.state = None
        self.timing = timing
    def record(self, generation, device, tick):
        self.state = (generation, device, tick)
    def wait_snapshot(self):
        return self.state

def duration(begin, end, generation, complete_through):
    a, b = begin.state, end.state
    if not begin.timing or not end.timing or a is None or b is None:
        return "hold: invalid marker"
    if a[:2] != b[:2] or a[0] != generation:
        return "hold: identity mismatch"
    if max(a[2], b[2]) > complete_through or b[2] < a[2]:
        return "hold: not complete or reversed"
    return b[2] - a[2]

a, b = Marker(), Marker()
a.record(7, "gpu-A", 10)
b.record(7, "gpu-A", 15)
wait = b.wait_snapshot()
assert duration(a, b, 7, 14) == "hold: not complete or reversed"
print("isolated interval:", duration(a, b, 7, 15))
b.record(8, "gpu-A", 28)
assert wait == (7, "gpu-A", 15)
print("wait snapshot:", wait)
print("mixed generation:", duration(a, b, 7, 28))
a.record(8, "gpu-A", 20)
print("interference included:", duration(a, b, 8, 28))
a.record(8, "gpu-B", 20)
print("mixed device:", duration(a, b, 8, 28))
assert duration(a, b, 8, 28) == "hold: identity mismatch"
assert duration(Marker(False), b, 8, 28) == "hold: invalid marker"
assert duration(Marker(), b, 8, 28) == "hold: invalid marker"
```

```console
$ python cuda_event.py
isolated interval: 5
wait snapshot: (7, 'gpu-A', 15)
mixed generation: hold: identity mismatch
interference included: 8
mixed device: hold: identity mismatch
```

The gate requires both markers to belong to the same intended generation and logical device; the timing events must have been recorded with timing enabled, both must have completed, and their timeline must not reverse. This models a conservative application check, not an exhaustive CUDA implementation or driver error table. The number eight is not a claimed GPU timing result or overhead measurement.

## Qualify a bounded accelerator staging run

Use an approved dedicated test GPU with a documented CUDA 12.8.1-compatible driver and toolkit; keep one known process, GPU UUID and explicit non-default stream per run. Check inventory and tool versions read-only from within the allocation:

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
nvcc --version
```

Those commands are proposed, not executed for this article. Verify the runtime actually loaded by the program as well as the build toolkit, using runtime/driver version calls in the harness. Fix the exact compiled binary, data size, launch grid, block size, precision, seed and warmup policy. Confirm that the job's selected CUDA ordinal maps to the recorded physical GPU and is not another tenant's allocation.

A useful warmup and measurement experiment is a small SAXPY kernel or deterministic stencil with known independent CPU output. Allocate separate bounded input/output buffers and initialize in the selected stream. Record a start event only after the intended setup (or explicitly include setup in a different measurement). Launch a fixed number of identical independent iterations or read/write alternating valid buffer generations; place a stop event afterwards.

In the staging harness implement this pseudocode, checking the status of every CUDA call:

```text
start = timing-enabled event
stop = timing-enabled event
stream = explicit non-default stream
initialize buffers and synchronize stream
warm up selected launch shape; synchronize and validate
reserve generation and unique sample identifiers
record start in stream; launch N intended kernels
check immediate launch errors
record stop in stream
synchronize stop; query both markers; check runtime errors
calculate elapsed time in milliseconds for start and stop
copy or otherwise obtain results; synchronize copy
compare output against independent expected values
emit sample only after correctness and identity checks
retire generation, then return marker handles to pool
```

For the first qualification run allocate a separate pair of timing events for each in-flight sample. Only introduce a pool when the code can prove that each sample consumed the marker results before handles are reused. A host synchronization with a bounded external job deadline is sufficient for this simple test. Distinguish an immediate launch error from a later asynchronous execution failure. If completion fails, do not record a latency of zero or treat the sample as a success. Do not use a timing-disabled event for elapsed time; use a separate dependency event if testing whether re-recording can be made safe at a consumer boundary.

Next, keep the known-result workload and compare a quiet single-stream run with an explicitly bounded second stream of independent benign compute in the same isolated process. Do not inject contention on another user's job. Log both sets of launch identities; check the output for both streams. Warm up equally and record all attempted, valid, failed and deadline-expired measurements. Repeat with the same number of completed validated work units and preserve raw intervals. A wider event interval under contention may be valid and important for service-level planning. A narrower interval that excluded queueing may not represent customer-observed improvement.

## Procurement and regression decision

Run a third mode measuring dispatch-to-completion with monotonic host timing around the whole controlled sequence, deciding whether host-to-device transfers, output copies and correctness checks are inside or outside. Organize the benchmark artifact by configuration, stream count, generation, launch count, elapsed pair and end-to-end time; keep the correctness verdict with every sample. Report sample distribution and valid count instead of mixing quiet and shared-device runs into one percentile. If event resolution and host enqueue overhead dominate extremely short launches, use a repeated fixed batch and separately disclose batch size and synchronization boundary rather than claiming nanosecond precision for each invocation.

Hold release if events were unrecorded, incomplete, incorrectly reused, timing-disabled, associated with other data or device identity, or if the outputs failed correctness. Hold comparability if concurrent-load conditions, synchronization boundaries or warmup changed. A qualified quiet result should not authorize multi-tenant latency until the intended sharing scenario passes on that actual configuration. Avoid making the next test more aggressive until the isolated test succeeds.

On timeout or asynchronous error, stop admission into the staging worker. Preserve versions, launch identifiers, marker generations, error statuses and small non-sensitive correctness artifacts. Tear down the test in the approved allocation; do not reset GPUs or change cluster scheduling/driver policy. Roll back the marker-pool optimization to one pair per sample or serialized admission if ownership cannot be demonstrated, then rerun the baseline. No GPU benchmark was executed for this article; the model and staged acceptance plan are distinct evidence.

## Related engineering guides

- [CUDA stream-ordered pool allocation lifetime](/writing/cuda-stream-ordered-memory-pool-lifetime-acceptance/)
- [PyTorch CUDA graph replay buffer contract](/writing/pytorch-cuda-graph-replay-buffer-contract/)
- [NCCL asynchronous completion and recovery](/writing/nccl-async-completion-recovery-acceptance/)

Related engineering method: [Qualify CUDA pitched-memory transfers by rectangle and byte stride](/writing/cuda-pitched-memory-rectangle-qualification/).
