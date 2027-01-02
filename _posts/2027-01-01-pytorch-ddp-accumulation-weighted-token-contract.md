---
layout: post
title: "Preserve global token weighting across PyTorch DDP accumulation windows"
seo_title: "PyTorch DDP no_sync: Unequal Microbatch Counts and Weighted Gradients"
description: "Validate synchronization boundaries, global denominators and optimizer updates when data-parallel workers accumulate different valid token counts."
summary: "A reference gradient demonstrates why rank-local or microbatch-local means can change the training objective despite agreeing worker replicas."
date: "2027-01-01T21:31:39-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pytorch-ddp-accumulation-weighted-token-contract/
tags: [PyTorch, DDP, Distributed Training, Gradient Accumulation, Token Counts, Benchmarking]
content_type: Technical guide
domain: Distributed AI training
reference_topics: [ai-training, accelerators, parallel-programming, benchmarking, reliability]
---

Smaller microbatches and accumulated gradients can let a training job fit an effective batch into accelerator memory while reducing the number of collective communication boundaries. But a gradient accumulated over unequal numbers of contributing examples or tokens may optimize a different objective if each microbatch loss is independently averaged and then given equal weight. All data-parallel ranks may agree on the final gradients, so replica consistency alone does not detect this. The problem is important for variable-length language-model sequences, masked training data and other ragged scientific learning workloads.

This procedure uses the **PyTorch 2.9** [DistributedDataParallel API](https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html), [distributed operations reference](https://docs.pytorch.org/docs/2.9/distributed.html) and [SGD API](https://docs.pytorch.org/docs/2.9/generated/torch.optim.SGD.html). DDP documents gradient averaging across workers in its ordinary reducer. Its `no_sync()` context accumulates gradients locally until the subsequent synchronized forward-backward pass; the forward must also execute inside that context. The procedure assumes all ranks participate in the same number of microbatch rounds within each accumulation window, the ordinary DDP reducer, one group, and a mean objective over independently weighted valid terms. It excludes uneven rank exhaustion/join modes, custom communication hooks, sharded model state, gradient clipping and mixed-precision scaling. Only the exact rational arithmetic fixture below ran locally; no PyTorch distributed process, GPU, collective or training trajectory was measured.

## Specify the objective and the denominator

Let W be the number of participating ranks. Each rank contributes a sequence of microbatches. For microbatch t on rank r, define S[r,t] as the sum of loss contributions over the valid prediction terms and N[r,t] as the corresponding count. If the intended objective is an equally weighted mean across valid terms in the whole accumulation window, the global denominator is N = sum of N[r,t] over all contributing ranks and rounds. The correct gradient is the sum of the corresponding loss-sum gradients divided by N.

Suppose every rank locally accumulates sum gradients multiplied by W/N. In the final synchronized ordinary DDP backward, the reducer averages the accumulated gradients across W ranks, resulting in the desired sum divided by N. The multiplication by W cancels *that reducer's* averaging; the division by N defines the scientific or training objective. Do not additionally divide each microbatch by the accumulation-round count unless that is deliberately part of the intended objective. Dividing each local loss by local valid count and then averaging across ranks gives the same result only under appropriate equal-weight conditions.

For weighted examples, replace N with the defined sum of weights if the objective is a weighted mean. If the model has several distinct loss components, such as a token-normalized cross-entropy plus a separate regularizer per optimizer step, preserve each component's defined normalization; blindly scaling every loss by token count can change the regularization term. For ordinary token prediction, count the terms that actually contribute to the reduction after applying masks/ignore policy, not the raw sequence lengths or tensor capacity. Check that the denominator excludes duplicate, invalid or truncated data according to the training contract.

The accumulation window should be described before the backward passes. One implementation can preassemble metadata for valid term counts and use a small group-wide count reduction before processing the microbatches. Another design can normalize gradients after summation if the optimizer and scaling state permit it. This guide uses the first method; both approaches require careful order, a defined positive denominator, and the same participating group.

## A rational known-answer test

Use scalar weight w=1 and a prediction w*x, with squared loss against zero. Each valid input x contributes gradient 2*x*x. Two ranks see four and three samples, with different subdivisions over two microbatches each. Every input is distinct. Under an equal-example mean, the desired gradient is 40. Equal rank means and equal microbatch means yield distinct wrong results. The following local Python fixture uses rational arithmetic and compares all three normalization formulas, without a framework or accelerator.

```python
from fractions import Fraction as F
ranks=[[[1],[2,3,4]],[[5,6],[7]]]
counts=[sum(len(b) for b in r) for r in ranks]
sums=[sum(2*x*x for b in r for x in b) for r in ranks]
N=sum(counts); W=len(ranks)
correct=sum(F(W*g,N) for g in sums)/W
rank_mean=sum(F(g,n) for g,n in zip(sums,counts))/W
micro_mean=sum(F(sum(2*x*x for x in b),len(b)) for r in ranks for b in r)/sum(len(r) for r in ranks)
print(f"rank counts={counts}; rank gradient sums={sums}; total={N}")
for label,value in [("global mean",correct),("mean rank means",rank_mean),("mean microbatch means",micro_mean)]:
    print(f"{label}={value} ({float(value):.6f})")
assert correct==40 and rank_mean!=correct and micro_mean!=correct
print("SGD update (w=1, lr=0.01):",float(1-correct/100))
```

Executed locally January 1, 2027 (ET):

```console
$ python ddp_weight.py
rank counts=[4, 3]; rank gradient sums=[60, 220]; total=7
global mean=40 (40.000000)
mean rank means=265/6 (44.166667)
mean microbatch means=541/12 (45.083333)
SGD update (w=1, lr=0.01): 0.6
```

The incorrect strategies produce finite gradients and could update every replica to the same wrong value. Replica equality is therefore a necessary but not sufficient check. The fixture treats each example as one valid prediction term; substituting actual valid token positions preserves the algebra for that mean objective, not every possible language-model training loss.

## Test the real accumulation window

The following documented two-rank PyTorch 2.9 staging script uses the ordinary DDP reducer. It initializes a one-parameter model, determines the global count using a group allreduce, accumulates two sum losses per rank with a shared denominator, and executes the optimizer once. The exact expected gradient and update were independently derived above. The first forward and backward are both inside `no_sync()`, while the second pair performs gradient synchronization. This sample uses float64 to exercise the accounting without reduced-precision underflow or overflow.

Use an approved isolated CPU allocation and Gloo for the first functional test. To qualify the GPU path separately, use two dedicated supported visible GPUs and NCCL (or the corresponding verified compatible distributed backend on the target platform), with distinct local device ordinals. The recipe does not test fabric throughput.

```python
import os
from contextlib import nullcontext
from datetime import timedelta
import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP

assert torch.__version__.split("+")[0].startswith("2.9.")
backend=os.environ.get("BACKEND","gloo")
assert backend in {"gloo","nccl"}
local=int(os.environ["LOCAL_RANK"])
device=torch.device("cuda",local) if backend=="nccl" else torch.device("cpu")
if backend=="nccl": torch.cuda.set_device(device)
dist.init_process_group(backend,timeout=timedelta(seconds=60))
try:
    W=dist.get_world_size()
    rank=dist.get_rank()
    assert W==2
    batches=([1],[2,3,4]) if rank==0 else ([5,6],[7])
    model=torch.nn.Linear(1,1,bias=False).to(device,dtype=torch.float64)
    with torch.no_grad(): model.weight.fill_(1)
    ddp=DDP(model,device_ids=[local] if backend=="nccl" else None)
    opt=torch.optim.SGD(ddp.parameters(),lr=.01)
    denom=torch.tensor(sum(map(len,batches)),device=device,dtype=torch.int64)
    dist.all_reduce(denom,op=dist.ReduceOp.SUM)
    N=int(denom.item())
    assert N==7
    opt.zero_grad(set_to_none=True)
    for t,values in enumerate(batches):
        scope=ddp.no_sync() if t<len(batches)-1 else nullcontext()
        with scope:
            x=torch.tensor(values,device=device,dtype=torch.float64).view(-1,1)
            (ddp(x).square().sum()*(W/N)).backward()
    grad=model.weight.grad.item()
    assert abs(grad-40)<1e-10,(rank,grad)
    opt.step()
    weight=model.weight.detach().item()
    assert abs(weight-.6)<1e-10,(rank,weight)
    print(f"rank={rank} terms={N} grad={grad} weight={weight}",flush=True)
finally:
    dist.destroy_process_group()
```

Save as `weighted_window.py` in private scratch in a pinned supported staging environment.

```bash
BACKEND=gloo torchrun --standalone --nproc-per-node=2 weighted_window.py
# Run this route only in an approved dedicated two-device allocation:
BACKEND=nccl torchrun --standalone --nproc-per-node=2 weighted_window.py
```

Require the expected result on both ranks, no asynchronous failures and successful launcher exit. The group timeout is a small-fixture setting, not an appropriate universal production policy. Deliberate mathematical negative controls belong in the independently calculated reference, rather than mismatching collective order on an accelerator allocation. Use a single-process full-batch reference for the actual model; compare the same represented values, initialization and intended loss. Test multiple accumulation windows to detect clearing gradients at the wrong boundary or applying optimizer updates multiple times.

The production code must handle a short final window collectively: all ranks must agree on its membership and the same normalization before backward. A rank with zero valid prediction terms may still need to execute the same forward/backward synchronization sequence with a mathematically zero, graph-connected contribution; a zero global denominator requires a declared group-wide skip or rejection. Do not have one rank return early from a synchronized window while another waits in the collective. Variable microbatch count and join processing are different contracts and need separate staged validation.

## Benchmark accepted training progress

Record requested and actual data terms, valid counts by rank and window, completed synchronization boundaries, finite gradient checks, applied optimizer updates, and accepted loss/validation trajectory. Compare the same model, optimizer, precision, effective data population and ordering, and count of successful updates. A changed learning objective or duplicated token processing is not equivalent work even when accelerator utilization improves. If adding automatic mixed precision, document its applied/ skipped update accounting and how/when gradient normalization and clipping interact; requalify with an independent reference.

Measure per-rank compute, collective exposure, denominator-reduction overhead, input staging, peak memory and wall time to the same accepted outcome. A fractional accumulation window can alter load balance and synchronization tails. A small count reduction may be negligible at one cluster scale and become visible when added to another critical path. The `no_sync()` approach reduces selected gradient synchronization boundaries, not all possible communication in the training model. It does not change the fact that a synchronized final round is limited by the participating ranks and required transfers.

If a candidate fails correctness or exceeds the operational envelope, restore the last known-good windowing and objective contract in a fresh job and restore a compatible approved checkpoint. Never splice gradients from a failed partial window into a new one without a validated recovery design. Count training work as accepted only after the global term ledger, gradient and update invariants, and task-quality gate close.

Related methods: [DDP communication hook numerical qualification](/writing/pytorch-ddp-communication-hook-numerical-contract/), [AMP applied-update accounting](/writing/pytorch-amp-applied-update-accounting/) and [distributed training topology](/writing/distributed-training-parallelism-topology/).
