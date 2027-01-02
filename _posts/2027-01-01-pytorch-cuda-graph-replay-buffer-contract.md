---
layout: post
title: "Accept PyTorch CUDA Graph replay only with stable buffer ownership"
seo_title: "PyTorch CUDA Graph Replay: Static Buffers, Output Lifetime and Correctness"
description: "Test PyTorch 2.9 CUDA Graph input storage, replay outputs, static shape admission and fallback before comparing accelerator latency."
summary: "Separate graph-launch overhead from incorrect stale inputs, output reuse, shape mismatch and unsafe concurrency."
date: "2027-01-01T18:32:45-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pytorch-cuda-graph-replay-buffer-contract/
tags: [AI Infrastructure, PyTorch, CUDA Graphs, GPUs, Inference, Benchmarking]
content_type: Technical guide
domain: AI serving architecture
reference_topics: [ai-inference, accelerators, software-environments, benchmarking, reliability]
---

A graph-captured inference path may be substantially faster than an eager path until the first new request arrives. If the caller merely assigns a new tensor to a Python variable instead of updating the captured storage, the graph can continue to read the old bytes. If the same output buffer is handed to two asynchronous clients, a later replay can overwrite it while the first client still owns its response. Average latency and CUDA utilization cannot reveal either bug reliably.

This guide targets **PyTorch 2.9 CUDA Graphs** as documented in the [versioned CUDA semantics notes](https://docs.pytorch.org/docs/2.9/notes/cuda.html#cuda-graphs). PyTorch describes graph replay in terms of fixed kernel arguments and virtual addresses; its API requires warmup before capture on a separate stream and persistent captured tensors for the lifetime of the graph. The API is documented as beta in that version. Capture eligibility includes fixed sizes and layouts and stable execution control flow; not all CUDA operations or host interactions can be captured. The following design does not assume an alternative accelerator backend implements the same behavior.

## Qualification starts with exact data ownership

Use an isolated compatible NVIDIA GPU and a pinned PyTorch 2.9 build. Record Python, PyTorch, CUDA build/runtime and driver, device, model revision, dtype, model evaluation mode, input dimensions and strides, allocator configuration and graph instance count. Verify environment compatibility first; PyTorch's CPU package cannot execute this CUDA procedure. Use a small synthetic known-answer path before loading model weights. Never force capture on an unsupported workload.

Map the application data boundaries: a request-owned source buffer is copied into a long-lived graph input; the graph computes into its associated output storage; a response-owned result is copied out before the next replay can overwrite the static output. Ownership must include stream synchronization. A CPU queue observing a Python function return is not proof that the GPU has completed writing its result. Use a single flight per graph instance as the safe baseline. More parallelism requires independent graph/input/output groups or rigorously validated synchronization and lifetime management.

The following unexecuted staging probe uses the PyTorch 2.9 graph APIs described in the CUDA semantics notes. It is intentionally single-threaded and uses the current stream for replay. It allocates only small tensors. Check availability and installed version; test in a dedicated process because unrelated CUDA activity during capture can violate capture constraints.

```python
import torch

assert torch.__version__.split("+")[0].startswith("2.9.")
assert torch.cuda.is_available()

def work(x):
    return 2 * x + 1

with torch.inference_mode():
    graph = torch.cuda.CUDAGraph()
    static_input = torch.zeros(2, device="cuda", dtype=torch.float32)
    # Complete prior initialization before warmup on a separate stream.
    main = torch.cuda.current_stream()
    warm = torch.cuda.Stream()
    warm.wait_stream(main)
    with torch.cuda.stream(warm):
        for _ in range(3):
            _ = work(static_input)
    main.wait_stream(warm)

    with torch.cuda.graph(graph):
        static_output = work(static_input)

    prior = []
    for pair in ((1., 2.), (3., 4.), (-2., 0.)):
        source = torch.tensor(pair, device="cuda", dtype=torch.float32)
        static_input.copy_(source)
        graph.replay()
        owned = static_output.clone()
        expected = work(source)
        torch.cuda.synchronize()
        torch.testing.assert_close(owned, expected, rtol=0, atol=0)
        prior.append(owned)
    torch.testing.assert_close(
        prior[0].cpu(), torch.tensor([3., 5.]), rtol=0, atol=0)
    torch.testing.assert_close(
        prior[1].cpu(), torch.tensor([7., 9.]), rtol=0, atol=0)
```

These integer-representable FP32 inputs and operations are simple enough for exact checks. The code is a proposed hardware procedure, not an output from an accelerator measurement. Serialization and cloning are intentionally included for a safe baseline; a real serving pipeline can use more targeted stream/event handoffs only after qualification. Pin model weights as well as input buffers. Reassigning model parameters, moving devices or changing storage during an active graph's lifetime requires a separately validated graph retirement and recapture plan.

## A local ownership oracle

The following Python 3.12.16 fixture ran locally. Python lists are used solely to demonstrate captured-reference semantics and overwritten buffers. This is not CUDA Graph code or a timing simulation. It reveals why distinct values on successive requests and a delayed check of the prior result belong in the integration test.

```python
static_input = [1, 2]
static_output = [0, 0]
bound_input, bound_output = static_input, static_output

def replay():
    bound_output[:] = [2 * v + 1 for v in bound_input]

replay()
assert static_output == [3, 5]
snapshot = static_output[:]
new_input = [3, 4]
static_input = new_input
replay()
assert static_output == [3, 5]
print("rebind: stale", static_output)
bound_input[:] = new_input
replay()
assert static_output == [7, 9]
assert snapshot == [3, 5]
print("copy into captured storage: fresh", static_output)
print("prior output retained by copy:", snapshot)
```

```text
rebind: stale [3, 5]
copy into captured storage: fresh [7, 9]
prior output retained by copy: [3, 5]
```

Never run an intentionally invalid GPU graph capture in a shared service to reproduce this illustration. Instead, assert storage identity and shape at the admission boundary and compare valid replays against eager results.

## Qualify graph variants before measuring performance

Create a finite graph registry keyed by the model release and device, dtype, effective batch dimension, sequence or feature geometry, strides/layout where relevant, and the validated operation path. Test shape boundaries explicitly. A graph for one shape is not a graph for another, even if the input contains the same number of bytes. Route unsupported shapes or dynamic-control-flow cases to an eager path or a separately captured variant. Admission must reject an inconsistent input before copying or replaying; do not attempt to rely on unspecified behavior from a mismatched capture.

For each supported bucket test repeated inputs with different values, two back-to-back result owners, known expected outputs, and fallback shapes. Compare real model outputs against the same weights, dtype and eager algorithm at an agreed task-specific tolerance. Include zero/near-zero values, overflow or underflow-sensitive ranges and the intended numerical masking behavior. Keep stochastic sampling outside the basic deterministic fixture unless graph and eager RNG behavior have a separate acceptance contract. If a model has mutable cache or recurrent state, validate that state across consecutive replays rather than simply checking independent predictions.

After correctness, measure capture and warmup duration, incremental resident/peak memory for graph variants, graph-hit fraction, accepted request latency and useful throughput for a fixed shape mix. Compare eager and graph paths with identical data preparation, stream synchronization, output ownership, and request concurrency. For CUDA timing of device operations, use events on the relevant streams; for service latency, use end-to-end client observations with synchronization at the completion boundary. Capture setup cost and fallback requests belong in cold-start and steady-mix accounting, not silently outside the service result.

Set the pass conditions before measurement: no stale inputs, preserved output ownership, correct eager comparison, explicit fallback coverage, peak residency below the staging allocation limit, and a workload-specific improvement in useful throughput or latency. More graph instances can improve concurrency at the expense of memory and initialization complexity. If the registry is large but actual graph hits are few, the serving benefit can disappear. If the contract fails, revert to the verified eager path through the normal staging rollout and retire graph instances after outstanding work is complete. Do not edit captured tensors or release storage while GPU work may still reference them.

Related Wirewalk guidance: [PyTorch GPU allocator OOM forensics](/writing/pytorch-gpu-allocator-oom-forensics/), [vLLM chunked-prefill token-budget qualification](/writing/vllm-chunked-prefill-token-budget-qualification/) and [inference goodput by service class](/writing/audit-inference-goodput-by-service-class/).

Related engineering method: [Qualify torch.compile shape guards and bucketed request admission](/writing/pytorch-compile-shape-guard-bucket-admission/).

Related engineering method: [Qualify CUDA executable graph updates and fallback generations](/writing/cuda-graph-executable-update-fallback-qualification/).
