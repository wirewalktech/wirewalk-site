---
layout: post
title: "Size PyTorch FSDP by transient all-gather residency, not by shard size"
seo_title: "PyTorch FSDP All-Gather Memory Peaks and Backward Prefetch Testing"
description: "Qualify FULL_SHARD versus SHARD_GRAD_OP, backward prefetch and wrap granularity using actual peak memory, correctness and accepted training throughput."
summary: "An accelerator sizing procedure that separates persistent per-rank state, transient unsharded parameters and overlapping collectives."
date: "2027-01-01T15:28:37-05:00"
category: AI Infrastructure
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/pytorch-fsdp-allgather-residency-acceptance/
tags: [PyTorch, FSDP, GPU Memory, Distributed Training, All-Gather, Capacity Planning]
content_type: Technical guide
domain: Distributed AI training
reference_topics: [ai-training, accelerators, hardware, benchmarking, networking]
---

Fully sharded training changes the memory and communication trade-off. Estimating memory as total parameter bytes divided by the device count may suggest a model will fit on a cheaper accelerator. That division describes only a component of its persistent state, not the temporary materialization of complete module parameters, activations, collective buffers, optimizer state, and other allocations present when a training step is executing. An engineer must qualify residency at the proposed wrap granularity, precision and launch topology rather than treat the shard ratio as a capacity guarantee.

This guide targets the original `FullyShardedDataParallel` wrapper, FSDP1, in PyTorch 2.8. Consult the version's [FSDP reference](https://docs.pytorch.org/docs/2.8/fsdp.html) for the sharding strategies, wrap policy, prefetch and all-gather rate limiter, and its [CUDA memory semantics](https://docs.pytorch.org/docs/2.8/notes/cuda.html) for allocator behavior. FSDP2's composable sharding APIs differ and are outside this guide. No GPU cluster or PyTorch installation was used for this article. A conservative illustrative byte-accounting fixture was exercised locally; the actual distributed qualification is proposed for authorized staging.

## The moments when a shard is not enough

In FULL_SHARD, FSDP materializes wrapped unit parameters for forward execution and frees the unsharded representation following forward. Backward materializes the parameters again; gradients are distributed and optimizer state is retained per shard. SHARD_GRAD_OP follows a different lifetime for parameters, retaining the materialized representation between forward and backward to reduce the need for a later parameter gather. Both can shard gradients and optimizer states, but they do not provide the same transient residency or communication schedule. Exact accelerator usage depends on module boundaries, tensor representation, stream ordering, allocator state and the workload.

The PyTorch 2.8 wrapper has a backward prefetch control. BACKWARD_PRE can overlap materialization of a following unit with the active gradient computation, increasing simultaneous residency. BACKWARD_POST changes the overlap order and can lower this pressure; the costs must be measured. Do not assume disabling prefetch automatically remedies capacity without impairing step time. The default all-gather limiter is designed to prevent the CPU issuer from driving too many consecutive materializations ahead of computation. A gap in CPU kernel submission may be an intentional rate limit, not in itself a fault. Keep that limiter enabled when first sizing the deployment.

## Use a transparent memory worksheet and declare its limits

Begin by inventorying unique trainable parameters (take shared/tied tensors into account), persistent bytes per rank for parameter shards, gradients and optimizer states, maximum live activation footprint and each wrapped unit's parameter bytes in the actual materialized precision. Include persistent allocator overhead and memory used outside PyTorch. Distinguish the initialization peak, first optimizer step (where state may be lazily created), steady-state peak and checkpoint/save or evaluation peak; the highest relevant peak determines the device requirement.

As a simple engineering budget, suppose an admitted phase has 9 GiB of persistent per-rank state and activations at its chosen microbatch. Two adjacent materialized units are 6 GiB and 4 GiB, and a 2 GiB separate overhead/headroom allowance is reserved. Conservatively counting their full sizes on top of the persistent budget yields 21 GiB. With one materialized unit the corresponding modeled budget is 17 GiB. This is illustrative arithmetic, not an FSDP memory formula: a sharded buffer may overlap the transient representation or remain live, and additional gradients, allocator fragmentation and runtime workspace may increase the real maximum. Counting both full units separately is a conservative assumption for this worksheet, not an implementation assertion. Review overlapping terms before applying it to a purchased device.

A rank-level measurement must supersede the worksheet. Never plan to consume the entire advertised device capacity. Record the organization's maximum accepted allocation/reservation and total resident bytes at representative pressure, and retain headroom for unexpected but eligible shapes, optimizer initialization, communication and recovery. Allocate enough staging capacity to exercise a deliberately smaller model before testing production-size models. Do not trigger known OOM scenarios on a shared machine.

## Verify numerical equivalence on a small controlled workload

Pin a PyTorch 2.8 build, its CUDA libraries and driver compatibility. Use a private, two-device scheduler reservation with NCCL and distinct GPU indices; confirm the device list against the allocation. Keep the same initialization, math mode, loss and model architecture across candidate strategies. The optimizer must be constructed after FSDP wrapping. The following is a proposed short correctness fixture; comparison against CPU can surface ordinary floating-point differences, so the tolerances here cover this deliberately small FP32 network, not mixed-precision real training.

Save as `fsdp_probe.py`:

```python
import os
from copy import deepcopy
from datetime import timedelta
import torch
from torch import nn
import torch.distributed as dist
from torch.distributed.fsdp import (
    FullyShardedDataParallel as FSDP, ShardingStrategy, BackwardPrefetch,
)
from torch.distributed.fsdp.wrap import ModuleWrapPolicy

assert torch.__version__.split("+")[0].startswith("2.8.")
assert os.environ["STRATEGY"] in ("FULL_SHARD", "SHARD_GRAD_OP")
assert os.environ["PREFETCH"] in ("BACKWARD_PRE", "BACKWARD_POST")
torch.backends.cuda.matmul.allow_tf32 = False
local = int(os.environ["LOCAL_RANK"])
device = torch.device("cuda", local)
torch.cuda.set_device(device)
dist.init_process_group("nccl", timeout=timedelta(seconds=90))
try:
    assert dist.get_world_size() == 2
    rank = dist.get_rank()
    torch.manual_seed(101)
    model = nn.Sequential(nn.Linear(4, 8), nn.Tanh(), nn.Linear(8, 2))
    oracle = deepcopy(model)
    model = FSDP(
        model, device_id=device,
        auto_wrap_policy=ModuleWrapPolicy({nn.Linear}),
        sharding_strategy=ShardingStrategy[os.environ["STRATEGY"]],
        backward_prefetch=BackwardPrefetch[os.environ["PREFETCH"]],
        limit_all_gathers=True,
    )
    optim = torch.optim.SGD(model.parameters(), lr=0.01)
    ref_optim = torch.optim.SGD(oracle.parameters(), lr=0.01)
    for step in range(3):
        x_all = torch.arange(16, dtype=torch.float32).reshape(4, 4)/16 + step
        local_x = x_all[rank*2:(rank+1)*2].to(device)
        optim.zero_grad(set_to_none=True)
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)
        loss = model(local_x).square().mean()
        loss.backward()
        optim.step()
        torch.cuda.synchronize(device)
        print(rank, step, torch.cuda.max_memory_allocated(device),
              torch.cuda.max_memory_reserved(device), flush=True)
        mean_loss = loss.detach().clone()
        dist.all_reduce(mean_loss)
        ref_optim.zero_grad(set_to_none=True)
        ref_loss = oracle(x_all).square().mean()
        torch.testing.assert_close(mean_loss.cpu()/2, ref_loss.detach(),
                                   atol=1e-5, rtol=1e-4)
        ref_loss.backward()
        ref_optim.step()
    with FSDP.summon_full_params(model, recurse=True, writeback=False):
        observed = list(model.parameters())
        expected = list(oracle.parameters())
        assert len(observed) == len(expected)
        for actual, desired in zip(observed, expected):
            torch.testing.assert_close(actual.detach().cpu(), desired.detach(),
                                       atol=1e-5, rtol=1e-4)
finally:
    dist.destroy_process_group()
```

```bash
for strategy in FULL_SHARD SHARD_GRAD_OP; do
  for prefetch in BACKWARD_PRE BACKWARD_POST; do
    STRATEGY="$strategy" PREFETCH="$prefetch" \
      torchrun --standalone --nproc-per-node=2 fsdp_probe.py || exit
  done
done
```

The peak measurements are written before full-parameter inspection, which can itself materialize more data. The test deliberately uses SGD without momentum, a small CPU reference, and equal local batch sizes; it is not a memory model for Adam or a real transformer. Do not add the CPU reference or a full-parameter inspection in a large measured run; use a separately approved validation plan. Capture initialization and any evaluation/checkpoint peaks using separate boundaries.

## Measure memory, overlap and accepted work

On a representative model, compare wrap-unit boundaries first with FULL_SHARD, then prefetch and sharding strategy one factor at a time. Keep optimizer, sequence distribution, microbatch, effective batch, accumulation, activation checkpointing, rank placement, model precision and training data fixed. Separate profiler runs from performance runs. For each rank record framework allocated/reserved peak bytes through the declared interval and total device usage from supported telemetry; do not sum maxima from independent moments into an invented timestamp. Across ranks report the worst observed peak. Compare known numerical or model-quality checks at the same training progress.

Inspect how many collective phases are exposed on the step critical path and how wrap granularity affects overlap. Smaller units can reduce individual materialization sizes but increase launch count and collective overhead. Larger units can use communication bandwidth efficiently while causing a peak near their gather boundary. A candidate is not an operational improvement merely because its peak is lower; the accepted time-to-train, recovery behavior and failure rate must also be acceptable.

## Decision and rollback

Approve only profiles with declared memory headroom at the largest eligible input, stable step time under representative topology, validated optimizer/parameter behavior and tested restart. If the candidate breaches memory gates or changes correctness, terminate the private trial and restart the previously admitted strategy and wrap configuration with its compatible checkpoint. Do not dynamically change sharding mode in a running process; use the documented checkpoint migration and restore method, with a separate verification before admitting new jobs. Reassess model and process counts whenever the hardware or software release changes.

Related: [GPU allocator OOM investigation](/writing/pytorch-gpu-allocator-oom-forensics/), [checkpoint portability](/writing/pytorch-reshard-checkpoint-portability/), and [distributed training topology](/writing/distributed-training-parallelism-topology/).

Related engineering method: [Qualify PyTorch activation-checkpoint recomputation with gradient and RNG-state evidence](/writing/pytorch-activation-checkpoint-rng-recompute-admission/).
