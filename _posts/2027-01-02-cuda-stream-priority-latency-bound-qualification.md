---
layout: "post"
title: "CUDA stream priority: qualify latency without assuming preemption"
seo_title: "CUDA stream priority: qualify request latency under contention"
description: "Test CUDA stream priorities, bulk-work granularity and dependency completion before treating a shared GPU as latency-isolated inference capacity."
summary: "A model and native test procedure distinguish a compute scheduling hint from a tail latency service guarantee."
date: "2027-01-02T05:38:44-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cuda-stream-priority-latency-bound-qualification/"
tags: ["CUDA", "GPU Scheduling", "AI Inference", "Latency"]
content_type: "Technical guide"
domain: "Accelerator contention and inference"
reference_topics: ["accelerators", "ai-inference", "benchmarking", "architecture-procurement"]
---

A single GPU often supports both an interactive inference path and a high-throughput background path. A CUDA host process can create streams with different priorities, but that setting is not a real-time reservation. A background kernel launched earlier may already occupy the critical resource when a latency-sensitive request arrives. A priority setting that improves a convenient microbenchmark can still miss the service objective when the bulk work has a different execution granularity or input dependency.

The [CUDA 12.8.1 Runtime API stream-management reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__STREAM.html) explicitly describes priorities as a hint to preferentially run work of higher priority when possible, but does not promise preemption of already-running work or another execution-order guarantee. Its convention is lower numerical values for higher priorities; a query returns the meaningful device range and an out-of-range request is clamped. The same reference says that in the current implementation the priority affects compute kernels, not host-to-device and device-to-host memory operations. These facts set the acceptance boundary. The CPU fixture here illustrates an intentionally simplified nonpreemptive model, not a GPU dispatcher or timing measurement.

## Separate priority, readiness and a deadline

Create explicit streams, record the priority returned by `cudaStreamGetPriority`, and separately record which work is ready to execute. A high-priority consumer waiting on an input event in another stream is not ready just because the request has been enqueued. A stream order or explicit dependency is a correctness constraint; preferential scheduling between ready resources cannot waive it. A request with a high-priority compute stage can still wait for copy, CPU staging, prior host submission or output completion.

A useful architecture record distinguishes these boundaries:

| Request milestone | Evidence |
|---|---|
| Arrival | Host monotonic timestamp when application admission begins |
| Submission | Recorded stream flags, effective priority, buffer ownership and enqueue timestamps |
| Ready | Explicit dependencies and input generation are complete |
| Compute complete | Runtime event or synchronization confirms this generation finished |
| Accepted result | Returned output passes the semantic contract and consumer delivery is complete |

The service class deadline belongs to arrival through accepted result unless the contract explicitly defines something else. Measuring just the high-priority kernel interval excludes some of the waiting that priority is intended to reduce. Logging a function return that indicates asynchronous submission is not equivalent to completion.

Avoid assuming that CUDA scheduling within one process establishes a policy across arbitrary processes, separate contexts, MPS clients or partitioned GPU profiles. Those boundaries require their own qualified configuration. If multiple streams share a kernel's data, establish buffer and event ownership before testing priorities. In particular independent compute streams do not turn writes to the same destination into valid concurrent results and a priority ordering is no protection against a race.

## Reproduce an ordering counterexample

Save the local fixture as `priority_model.py`. Its integer time units are arbitrary and independent of any device frequency. Its one-resource scheduler starts ready work, prefers lower priority numbers and never interrupts the active job. This is an allowed simplified scheduling behavior consistent with the absence of a preemption guarantee, not a prediction of how CUDA dispatches thread blocks or overlaps kernels. The split bulk job has an explicit dependency between chunks. Both bulk variants spend eight modeled units on bulk work.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Work:
    name: str
    arrival: int
    duration: int
    priority: int
    after: str = ""

def simulate(work):
    now, done, out = 0, {}, []
    remaining = list(work)
    while remaining:
        ready = [w for w in remaining if w.arrival <= now
                 and (not w.after or w.after in done)]
        if not ready:
            now += 1
            continue
        w = min(ready, key=lambda w: (w.priority, w.arrival, w.name))
        out.append((w.name, now, now + w.duration))
        now += w.duration
        done[w.name] = now
        remaining.remove(w)
    return out

arrival = [Work("latency", 1, 1, -1)]
long = simulate([Work("bulk", 0, 8, 0), *arrival])
split = simulate([Work("bulk0", 0, 2, 0),
                  Work("bulk1", 0, 6, 0, "bulk0"), *arrival])
dependent = simulate([Work("producer", 0, 4, 0),
                      Work("consumer", 1, 1, -1, "producer")])
assert long[1] == ("latency", 8, 9)
assert split[1] == ("latency", 2, 3)
assert dependent[1] == ("consumer", 4, 5)
print("long:", long)
print("split:", split)
print("dependent:", dependent)
```

```console
$ python priority_model.py
long: [('bulk', 0, 8), ('latency', 8, 9)]
split: [('bulk0', 0, 2), ('latency', 2, 3), ('bulk1', 3, 9)]
dependent: [('producer', 0, 4), ('consumer', 4, 5)]
```

The important outcome is the existence of a wait even though the latency workload has the higher priority. In the model an arrival at unit one cannot interrupt the eight-unit bulk operation. Exposing a two-unit chunk permits another scheduling decision; the independent urgent job is admitted earlier. The dependency case demonstrates a different cause of waiting: the urgent consumer is not eligible until its producer finishes, even if its own service priority is greater.

Real GPUs have multiple scheduling resources, resident thread blocks, transfers and launch overhead. Splitting a kernel may add overhead or memory traffic, change intermediate state, reduce useful throughput, or change a numerically sensitive reduction order. A useful experiment isolates work granularity while testing correctness. It cannot take the two-unit model as a SLA or general upper bound. The CUDA API describes the hint rather than a deterministic scheduler with a documented maximum wait of one kernel.

## Prepare a bounded target experiment

Use a development device reserved explicitly for the test. Record device model, driver, toolkit, effective application binary, clock/power telemetry context and memory allocation policy, and define a maximum test size and timeout compatible with the local queue. Do not modify clock policy, privileged GPU controls, compute mode or another workload. Before any contention trial run a bounded standalone high-priority workload and bulk workload, checking every output. Use independent buffers or a dependency-ordered producer/consumer path, not a deliberately racing kernel.

In a small CUDA 12.8.1 harness, query `cudaDeviceGetStreamPriorityRange(&leastPriority, &greatestPriority)`. Create two explicit streams using `cudaStreamCreateWithPriority(..., cudaStreamNonBlocking, requestedPriority)` and inspect their actual values using `cudaStreamGetPriority`. If the meaningful range has no distinct values, record that result and stop interpreting the priority A/B as different priorities. Do not hard-code assumed values from another accelerator. Use RAII or equivalent checked cleanup for every stream and allocation.

Construct a bounded background kernel that computes real known-answer work, for example a per-element affine transform repeated a controlled number of times on distinct elements. Create two equivalent background variants, one coarse and one divided into chunks of equal total problem size. Split along independently owned work units or persist the exact relevant intermediate state at the boundary so the output remains identical. Pick small independent urgent kernels with inputs that change on every trial; check their outputs so an optimization or stale result cannot make them appear instantaneously complete. Record enqueue and completion error codes at each run.

Induce arrival pressure using a host test driver with a saved request sequence and fixed delay offsets relative to the bulk submission. Do not infer GPU overlap solely from host enqueue timestamps; capture profiler evidence of representative time windows using the version-appropriate tools. Start with a single background request and a single independent urgent request before adding any repeated arrival pattern. For the dependency case, enqueue a bounded producer and record a CUDA event for that producer, then insert `cudaStreamWaitEvent` in the consumer's stream before its work. Verify the generation of the consumed data, not just that a specific event handle exists.

Use stream synchronization or event completion observations and copy results back before releasing the relevant buffer. If a kernel reports an asynchronous failure, stop testing new work and preserve the error context. Do not use a device reset on a shared worker as a recovery strategy. End the isolated process normally if possible and escalate persistent faults to the site's established isolated-node handling process. No specific CUDA kernel or profiler command was executed for this guide.

## Compare the correct controls

Use the same saved request sequence, same input, same logical bulk work and acceptance checks in a paired experiment. Include standalone urgent work, equal-priority contention, distinct-priority contention, shorter bulk work units at equal priority, and shorter units with distinct priority. Include the dependency case only when modeling the real request path; its dependency cannot be removed as if it were an optimization. Include a copy-dominated path where appropriate to show that compute stream priority is not a copy-priority contract.

Report completed accepted urgent requests, arrival-to-completion median and tail with sample counts, deadline misses and rejected requests. Report bulk useful-work throughput and lost progress or unfinished work separately. A small number of intentionally staggered arrivals is a correctness and reproduction control, not enough observations to estimate a production p99. Use a separate adequately sampled representative schedule with warm and cold phases distinguished. If the urgent path has increased timing variance, check whether it comes from active compute residency, input readiness, host submission, output copying or queue saturation before changing the next knob.

Do not provision one GPU by summing independently benchmarked service rates. Pick the smallest useful test cohort that spans background and urgent work and use matched output requirements. If reducing bulk chunk size meets latency objectives, compare its launch overhead, energy per accepted result and background throughput against the coarse workload. If the required tail is not defensible under the admitted arrival rates, isolate the service class on a separate supported GPU, reduce concurrent background admission or revise the SLA only through an explicit owner decision. Keep the previous admitted schedule available and drain test streams before swapping configurations. An unsupported hard latency promise is not a software success.

See [GPU clock event triage](/writing/gpu-clock-event-triage/) for timing context and [NVIDIA MIG Slurm profile admission](/writing/nvidia-mig-slurm-profile-admission/) for independently qualified capacity boundaries. Stream priority complements rather than replaces resource isolation.
