---
layout: "post"
title: "Qualify CUDA persisting L2 windows under concurrent workloads"
seo_title: "CUDA Persisting L2 Cache: Window Sizing and Concurrency Tests"
description: "Validate CUDA 12.8 L2 cache set-aside support, window policy, concurrent capacity pressure and reset behavior against useful accelerator work."
summary: "Model competing persistence hints, then qualify isolated and concurrent GPU workloads without treating a cache hint as a reserved partition or a measured hit rate."
date: "2027-01-02T01:31:56-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cuda-persisting-l2-window-concurrency-qualification/"
tags: ["CUDA", "GPU", "L2 Cache", "Memory", "Benchmarking", "Concurrency"]
content_type: "Technical guide"
domain: "GPU memory hierarchy"
reference_topics: ["accelerators", "hardware", "parallel-programming", "benchmarking", "reliability"]
---

A GPU kernel that reuses a table repeatedly may benefit from preferential L2 retention. A multi-stream inference worker or numerical simulation can eventually have several such tables, and a cache policy that improved the first workload may interfere with another. The architecture question is how much preferential cache use remains credible once all simultaneously active windows are considered, rather than whether a single kernel wins an isolated test.

The [CUDA 12.8.1 Programming Guide, device memory L2 access management](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-c-programming-guide/index.html#device-memory-l2-access-management) defines cache set-aside, access-policy windows and their restrictions. The corresponding [stream management API](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__STREAM.html) documents stream attributes. This is a planning and qualification guide, with an executed local capacity arithmetic fixture only. No actual accelerator cache counter or timing was measured.

## Define a preference budget, not a reserved business quota

The programming guide describes L2 persistence controls on devices of compute capability 8.0 and later. An application can request allocation of part of L2 for persisting access via `cudaDeviceSetLimit(cudaLimitPersistingL2CacheSize, bytes)` where supported. Query the resulting limit and device properties rather than treating the requested number as effective. Preferential retention applies to global memory accesses within a stream's configured access window (or the corresponding graph-kernel attribute). Normal global accesses can use unused set-aside capacity. Persisting lines are not locked or guaranteed resident.

The window describes a contiguous range of application global-memory addresses with two access properties. A `hitRatio` parameter is a hint controlling the approximate fraction classified as hit-property accesses; it is not a measured L2 hit rate. A common arrangement uses a persisting hit property and normal or streaming miss property. Under a pressure scenario, lowering the ratio can reduce competition. The architecture and memory access pattern affect the selection distribution, so multiplying extent by ratio is a useful conservative screening heuristic, not an exact byte count or guarantee of residency. The heuristic used below assumes distinct disjoint regions and broad repetitive access. Overlapping windows and sparse accesses require separate treatment.

NVIDIA documents that L2 set-aside is disabled in MIG mode. Under MPS the set-aside limit is governed by server startup configuration rather than amended by calls from the application. Do not set MPS environment variables or change MIG slices on a shared system for this experiment. For the first native test use a dedicated approved full GPU with compatible capability and documented isolation status. Hold rather than substitute defaults if configuration is unknown.

| Observable | Capture | Why |
|---|---|---|
| Device capacity | l2CacheSize, persistingL2CacheMaxSize | Hardware bounds, not entitlement |
| Effective set-aside | cudaDeviceGetLimit | Runtime readback |
| Maximum window | accessPolicyMaxWindowSize | Upper bound for each window |
| Simultaneous work | stream/window/ratio census | Shared pressure matters |
| Intended result | exact or tolerance-qualified numerical oracle | Guard useful work |
| Whole-path timing | matched device interval and validated results | Separate cache from service claims |

Make the concurrency census part of the application/configuration release manifest. Record allocation lifetime, not simply a pointer value that might be reused after free. Disable a stream window before that region is retired or reassigned.

## Local screening fixture

Save the following as `l2_share.py`. MiB and ratios here are invented inputs, not device inventory. Distinct regions of 12 MiB compete for a model 16 MiB set-aside. The arithmetic gate compares their summed extent-ratio products; it deliberately does not predict an actual hit rate or runtime.

```python
# Capacity planning model only, not an L2 simulator.
from fractions import Fraction as F

def budget(set_aside, windows, max_window):
    if set_aside <= 0 or max_window <= 0:
        return "unsupported"
    terms = []
    for name, extent, ratio in windows:
        if not (0 < extent <= max_window and 0 <= ratio <= 1):
            return "invalid window"
        terms.append(extent * ratio)
    demand = sum(terms, F(0))
    return demand, "within" if demand <= set_aside else "oversubscribed"

cases = [
    ("isolated", [("A", 12, F(1))], (F(12), "within")),
    ("both preferred", [("A", 12, F(1)), ("B", 12, F(1))],
     (F(24), "oversubscribed")),
    ("weighted", [("A", 12, F(3,4)), ("B", 12, F(1,2))],
     (F(15), "within")),
    ("oversize", [("A", 33, F(1,2))], "invalid window"),
]
for label, windows, expected in cases:
    answer = budget(16, windows, 32)
    assert answer == expected
    if isinstance(answer, tuple):
        print(f"{label}: {answer[0]} MiB equivalent, {answer[1]}")
    else:
        print(f"{label}: {answer}")
assert budget(0, cases[0][1], 32) == "unsupported"
print("no set-aside: unsupported")
```

```console
$ python l2_share.py
isolated: 12 MiB equivalent, within
both preferred: 24 MiB equivalent, oversubscribed
weighted: 15 MiB equivalent, within
oversize: invalid window
no set-aside: unsupported
```

A 15 MiB equivalent result is a candidate for native experiments, not a promise that all wanted data fit. Equal preference for independently sized windows can be suboptimal if workload A reuses its table more often or must meet a tighter tail target. Choose ratios as predeclared variants, not as performance numbers inferred from the model.

## Read back the hardware contract

In dedicated staging, pin CUDA 12.8.1 toolkit/runtime, compatible driver, physical UUID, accelerator SKU, clocks/power policy and process version. Use two small bounded data allocations and a deterministic compute workload that makes repeated traversals of read-mostly values. Reserve scratch and write result buffers separately. A simple weighted integer-representable accumulation across a bounded small value domain is suitable; independently calculate each output vector and avoid reductions that require unrealistic bitwise equality in different floating-point orders.

Read-only inventory measures (proposed and unexecuted) include:

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
nvcc --version
```

Use the matching runtime calls from a short initialized process to query the properties and existing limit. Check every return status. Clip a deliberately modest selected set-aside size against `persistingL2CacheMaxSize`; validate each window against `accessPolicyMaxWindowSize` and actual backing allocation. A zero capability or unsupported query is not a qualified cache-policy test.

The following is C++-style pseudocode of the policy sequence; the test kernel, memory and stream handles must already have been initialized, and the surrounding harness must check all return codes.

```text
read cudaDeviceProp and initial persisting L2 limit
confirm exclusive non-MIG/non-MPS staging context
set selected persistingL2CacheSize limit and read back effective value
for each stream:
    configure cudaStreamAttrValue.accessPolicyWindow:
        base_ptr = live allocation address
        num_bytes = validated bounded window
        hitRatio = specified fraction
        hitProp = cudaAccessPropertyPersisting
        missProp = cudaAccessPropertyNormal
    cudaStreamSetAttribute(stream, cudaStreamAttributeAccessPolicyWindow, &attr)
run bounded repetitions, synchronize and verify all numerical results
for each stream: synchronize and disable its window (num_bytes = 0)
cudaCtxResetPersistingL2Cache() in this dedicated context
restore initial cache limit and read it back
```

The reset removes preferential status; it is not evidence that all device memory was zeroed or every cache physically emptied. Do not use a blanket reset while unrelated work in the same context depends on persisting accesses. Check whether the dedicated context can be safely retired; do not perform a driver/device reset.

## Benchmark factorial rather than isolated best-case

First run both kernels with normal policy in serial and concurrent modes. Then run A and B alone with valid isolated preferred windows. Repeat concurrent A+B with both high preference, and again with ratios whose model demand is comfortably below capacity. Include a phase after disabling persistence to examine performance of a distinct ordinary streaming workload; use the same phase order across compared candidates, or randomize entire blocks and disclose warmup/reset sequences. Cross-stream interference can be real even if every stream's own events are valid.

Fix input arrays, iterations, memory extents, compute geometry, concurrent launch relationships and output oracle across variants. Capture normal versus modified cache policy and actual interval and operation counts. Only use profiling metrics whose availability, units and collection mode are verified for that installed GPU and profiler. A profiler that serializes concurrent kernels or causes replay is a different run condition. Never treat a reported hit ratio configuration as hardware telemetry. Report each workload's own completion time and correctness plus total useful throughput; an aggregate gain can hide a regression of a latency-sensitive service.

Hold if device mode, actual set-aside limit, window bounds or workload overlap cannot be verified, or if calibration changes are uncontrolled. Compare repeated distributions and impose service-specific performance and fairness budgets defined before measurements. If one stream benefits but another exceeds its predeclared limit, reduce the preference budget, disable the optional optimization or separate the workloads, retest the normal-policy baseline and preserve the configuration and raw run evidence. No cache performance claim is made by this article.

## Related engineering guides

- [CUDA stream-ordered memory pool lifetime](/writing/cuda-stream-ordered-memory-pool-lifetime-acceptance/)
- [Nsight Systems compute and cache analysis](/writing/nsight-systems-compute-cache-core-analysis/)
- [CUDA event timing generation qualification](/writing/cuda-event-timing-generation-qualification/)
