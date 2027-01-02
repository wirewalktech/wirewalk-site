---
layout: post
title: "Diagnose PyTorch GPU out-of-memory failures without guessing"
seo_title: "PyTorch GPU OOM Diagnosis: Allocator Fragmentation and Memory Capacity"
description: "Separate true GPU memory exhaustion from caching, fragmentation and outside allocations using a rank-level PyTorch memory acceptance procedure."
summary: "Use phase-scoped allocator measurements, driver observations and bounded replay to find which GPU memory limit a workload actually reaches."
date: "2026-12-26T12:05:00-05:00"
category: GPU Infrastructure
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/pytorch-gpu-allocator-oom-forensics/
tags: [GPU, PyTorch, CUDA, Memory, Troubleshooting]
content_type: Technical guide
domain: GPU and accelerator systems
---

A CUDA out-of-memory error is not a purchase order. A model that fails in a particular batch shape, rank or transition might have reached genuine device capacity, but allocator state, long-lived buffers and allocations outside the framework can change the outcome. Buying a larger accelerator before diagnosing the allocation boundary may buy expensive headroom around a software defect.

This procedure is scoped to the CUDA caching allocator in PyTorch 2.8. Its [CUDA memory-management documentation](https://docs.pytorch.org/docs/2.8/notes/cuda.html#memory-management) distinguishes tensor allocations from the allocator's managed memory. The difference is not automatically reclaimable space or fragmentation. [PyTorch memory statistics](https://docs.pytorch.org/docs/2.8/generated/torch.cuda.memory.memory_stats.html) provide allocator-specific counters. CUDA and driver observations provide another scope entirely.

## 1. Define the failing operating point

Take a dedicated staging GPU or a small isolated allocation, not an accelerator concurrently running somebody else's training. Fix the exact model and precision, activation checkpointing policy, optimizer, maximum sequence length, microbatch, sharding, number of ranks, framework build, allocator backend and device assignment. Keep the last successful input shape and the first failing one. Capture the failing allocation request or exception, rather than treating a screenshot of memory occupancy as a diagnosis.

Construct a bounded workload using non-sensitive input shapes and repeat only the smallest failure-provoking sequence. Record individual ranks: a single rank's failure may be concealed by an average across GPUs. Do not reset the GPU or flush other processes. A failing allocator can leave a worker in a nonrepresentative state; use a new process for each comparison.

## 2. Record three memory scopes

Within the worker at a named phase, call the collector below. Choose explicit phase boundaries—after model load, first forward, backward, optimizer step, and the transition to longer sequences. It synchronizes the device to align the observation, so do not include the collector's cost in performance comparisons. The snippets are documented inspection steps for a PyTorch 2.8 CUDA worker; no device execution has been performed here.

```python
import json
import torch

def record_memory(phase, device=None):
    device = torch.cuda.current_device() if device is None else device
    torch.cuda.synchronize(device)
    free, total = torch.cuda.mem_get_info(device)
    stats = torch.cuda.memory_stats(device)
    result = {
        "phase": phase,
        "device": device,
        "driver_free_bytes": free,
        "driver_total_bytes": total,
        "allocated_bytes": torch.cuda.memory_allocated(device),
        "reserved_bytes": torch.cuda.memory_reserved(device),
        "interval_peak_allocated_bytes": torch.cuda.max_memory_allocated(device),
        "inactive_split_bytes": stats.get("inactive_split_bytes.all.current"),
        "ooms": stats.get("num_ooms"),
        "alloc_retries": stats.get("num_alloc_retries"),
    }
    print(json.dumps(result), flush=True)

# Before the bounded phase being investigated:
torch.cuda.reset_peak_memory_stats()
# Call record_memory("after-forward") at the phase boundary.
```

The reset affects peak counters, not the workload's allocations. Use it on the current device before each named measurement window and separately track the run-wide high-water mark.

| Observation | What to investigate next |
| --- | --- |
| Live tensor peak rises toward device capacity, reproducibly at the same phase | Model/activation/optimizer demand; identify the irreducible rank peak and change batch, sharding or memory strategy. |
| Native allocator has substantial inactive split memory, allocation retry counts increase, active demand has not risen similarly | Fragmentation is plausible; replay the shape order and compare allocator statistics with a fresh process. |
| Driver-used memory rises without matching PyTorch reserved growth | Other processes, contexts, library allocations or other allocators. Observe device ownership and library activity separately. |
| Driver occupancy remains high after tensors are released | The framework may be retaining reusable memory; measure allocated versus reserved and the ability to run the next bounded input. |

Do not derive outside memory by subtracting process allocator occupancy from total GPU usage unless the device is isolated and scope/timestamp are matched. Even then it is a residual, not proof of a particular library allocation.

## 3. Replay before changing allocator policy

Run four cases: fixed shape in a fresh process; the successful-to-failing variable-shape order; the same shape order with one targeted code or allocation-policy change; and a repeat of the original baseline. Preserve time to result, actual model output and the phase-level statistics. A reported peak before an exception may not include the failed allocation request; retain the exception itself.

Only after the native backend's counters support the fragmentation hypothesis should an allocator fragmentation option be tested. PyTorch 2.8 documents `max_split_size_mb` as a last-resort native-allocator tuning option; it is not meaningful for the asynchronous CUDA allocator. Some statistics differ between backends. Test one setting in newly launched workers, with the exact previous launch environment saved. Reject the candidate if successful computation is bought at unacceptable latency or if its results change unexpectedly. Remove the experimental variable and restart the staged worker for rollback.

## 4. Decide whether the capacity is adequate

A defensible acceptance record names the worst supported input envelope, feasible microbatch and sharding, rank-level high-water marks, failure/retry counts, and verified time to completed result. If a workload needs more physical memory, document the remaining shortfall for that exact configuration. If it passes only with fixed input shapes, classify that dependency as an operational constraint.

A single successful short run is not enough for a long-lived service. Include long-shape transitions, repeated evaluation/training phase changes, and a repeat from cold process state. Select headroom from observed variation and service requirements, rather than a universal percentage. Compare this memory evidence alongside [rank-aware job diagnosis](/writing/slurm-job-failure-memory-exit-code-debugging/) and [the GPU benchmark collection](/guides/gpu-benchmarking/). This method does not establish a hardware-specific memory capacity or performance number without actual measurements.

[More in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).

Related engineering method: [Accept PyTorch CUDA Graph replay only with stable buffer ownership](/writing/pytorch-cuda-graph-replay-buffer-contract/).

Related engineering method: [Accept CUDA stream-ordered memory pools only after proving every buffer lifetime](/writing/cuda-stream-ordered-memory-pool-lifetime-acceptance/).
