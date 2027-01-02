---
layout: post
title: "Qualify PyTorch activation-checkpoint recomputation with gradient and RNG-state evidence"
seo_title: "PyTorch Activation Checkpointing: RNG State, Gradient Correctness and Memory Qualification"
description: "Test activation-checkpoint replay and random state preservation before comparing GPU training memory savings or accepting a distributed deployment."
summary: "Compare actual gradients and future random draws on a fixed stochastic region; measure valid memory/compute tradeoffs only after recomputation passes."
date: "2027-01-01T22:36:16-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pytorch-activation-checkpoint-rng-recompute-admission/
tags: [PyTorch, AI Training, Activation Checkpointing, GPU Memory, Reproducibility, Benchmarking]
content_type: Technical guide
domain: Distributed AI training
reference_topics: [ai-training, accelerators, parallel-programming, benchmarking, reliability]
---

Activation checkpointing can enable a training configuration whose saved forward activations do not fit in the selected accelerator memory. Rather than preserve every intermediate needed by backward, the framework recomputes selected intermediates as they are required. This tradeoff is quite different from a persistent training checkpoint saved to storage: activation checkpointing changes execution during a forward/backward pair, while a persistent model and optimizer checkpoint supports recovery across runs. It is also different from reducing tensor precision. If the recomputed region consumes randomness or mutable state, the capacity improvement is irrelevant unless backward is compatible with the real forward pass.

This guide pins behavior to [PyTorch 2.8 torch.utils.checkpoint](https://docs.pytorch.org/docs/2.8/checkpoint.html), including its RNG preservation, device inference and non-reentrant behavior. The freeze on the test version is intentional, even if a later production release is available. The procedure isolates a small random-mask computation; the only executed local fixture is an independent Python mathematical model, not a PyTorch or accelerator run. PyTorch was not installed in the authoring execution environment.

## Understand what a checkpointed region promises

The non-reentrant checkpoint implementation is recommended in the PyTorch 2.8 documentation and can terminate recomputation after intermediates needed for backward have been obtained. The reentrant implementation reruns the entire region during backward and has additional API and autograd restrictions. Do not change between them as an undocumented experimental variable. Explicitly supply `use_reentrant=False` for this exercise. The actual deployed mode, including any wrappers, belongs in the test record.

PyTorch explains that RNG state is normally saved and restored when checkpointing to reproduce the stochastic forward behavior; turning preservation off can reduce the overhead of that mechanism, but comparing it with unchecked recomputation is not automatically a comparison of equivalent training. The documentation describes saving CPU state plus one inferred device type (with CUDA prioritized when present); additional kinds of devices are not covered by this mechanism. Moving tensors to an unforeseen device within the function also defeats the guarantee. This matters for implementations that stage work onto another CPU or accelerator or use custom random-number streams. Record global and custom generator use, the devices on which random values are generated, and every stochastic operation inside the region.

A different RNG source, device-dependent code path, mutation of a buffer used during backward, or a global variable whose value changes after forward can undermine the replay. The PyTorch checkpoint reference specifically warns about differences between backward invocation and forward invocation. A matching shape and identical loss before backward are therefore not correctness evidence. In PyTorch 2.8, the non-reentrant default `determinism_check` checks recomputed tensor shape, dtype and device, not their numerical values. This explains why a mask of the correct length with the wrong contents can be particularly dangerous. It is necessary to compare actual gradients or model updates, not simply to assert there was no exception.

The eager procedure here deliberately excludes compilation; the PyTorch 2.8 checkpoint docs note that under torch.compile the preserve-RNG-state flag behavior differs (state is always preserved). A compiled or fused implementation needs separate measurement with actual compiler and backend. Do not use the eager negative control as an expected outcome of every compiled configuration.

## Model the mathematical failure before any GPU run

Consider a loss L = sum((x × m)^2) with a mask m consisting of zero or two, where x denotes the input vector. For a fixed mask, the derivative with respect to each input x[i] is 2 × x[i] × m[i]^2. If backward consumes another mask, the gradient can differ even when both forward and replay have valid values and shapes. The independent Python model uses one random.Random object, not PyTorch's generator or its stochastic algorithms. It demonstrates preservation and restoration of the forward and subsequent generator states in an explicit ledger. It cannot represent framework checkpoint internals, CUDA RNG implementation, distributed RNG or time overhead.

```python
import random
R=random.Random(2027)
x=[1,2,3,4,5,6,7,8]
def mask():
    return [2*int(R.random()>=.5) for _ in x]
s=R.getstate()
forward_mask=mask()
after=R.getstate()
baseline_tail=R.random()
# replay the forward random choices, then restore post-forward state
R.setstate(s)
recomputed=mask()
R.setstate(after)
matched_tail=R.random()
grad=lambda m:[2*a*w*w for a,w in zip(x,m)]
assert recomputed==forward_mask
assert matched_tail==baseline_tail
R.setstate(after)
unchecked=mask()
assert unchecked!=forward_mask
assert grad(unchecked)!=grad(forward_mask)
print("forward mask:",forward_mask)
print("matched gradients:",grad(recomputed))
print("unpreserved replay:",grad(unchecked))
print("post-forward random state restored:",matched_tail==baseline_tail)
```

Executed locally January 1, 2027 (ET):

```console
$ python checkpoint_rng_model.py
forward mask: [0, 0, 0, 0, 0, 2, 0, 0]
matched gradients: [0, 0, 0, 0, 0, 48, 0, 0]
unpreserved replay: [8, 0, 24, 0, 40, 0, 0, 64]
post-forward random state restored: True
```

The matched gradient has its nonzero contribution at the sixth entry, which is exactly 2 × 6 × 4 = 48. The unpreserved replay has different nonzero positions and therefore supplies an inconsistent derivative. The next random draw also matches only when the model restores the state following the original forward sequence. This is particularly important for adjacent stochastic regions that may execute after backward. It is not evidence that every similar policy restores all RNG sources automatically.

## Execute an eager candidate with PyTorch on a disposable worker

Use a self-contained virtual environment already provisioned from the site's approved package artifact. Record `torch.__version__`, Python version, CPU architecture, if applicable the job-visible GPU and driver, accelerator runtime and the actual selected device. Do not perform package or driver upgrades on a running cluster to obtain this experiment. Use PyTorch 2.8 eager mode first; compare a production compiled or distributed path later in a fresh test allocation. On CPU, the small probe needs no GPU. On a GPU it allocates just a small vector in the allocation-visible CUDA device. There is no real training dataset, optimizer, distributed process group or shared checkpoint file.

Save the following as `recompute_mask.py`. It supplies a stochastic mask inside a checkpointed function. The same integer seed and input are supplied to each independent trial. The comparison covers the loss, gradient values and random draws following backward. The deliberately disabled RNG-preservation case is a harness sensitivity check, not a suggested deployment setting.

```python
import argparse
import torch
from torch.utils.checkpoint import checkpoint
p=argparse.ArgumentParser()
p.add_argument("--device", default="cpu", choices=["cpu","cuda"])
args=p.parse_args()
device=torch.device(args.device)
if device.type=="cuda" and not torch.cuda.is_available():
    raise SystemExit("requested CUDA not available")
# Choose one allocated device only; no model-internal device moves.
print("torch",torch.__version__,"device",device)
def region(x):
    scale=(torch.rand_like(x)>=0.5).to(x.dtype)*2
    return (x*scale).square().sum()
def trial(mode):
    torch.manual_seed(714)
    x=(torch.arange(1,1025,device=device,dtype=torch.float32)
       .requires_grad_())
    if mode=="eager":
        value=region(x)
    else:
        value=checkpoint(region,x,use_reentrant=False,
                         preserve_rng_state=(mode=="preserve"))
    value.backward()
    grad=x.grad.detach().cpu().clone()
    tail=torch.rand(16,device=device).cpu()
    return value.detach().cpu(),grad,tail
base=trial("eager")
ok=trial("preserve")
bad=trial("no-preserve")
verify=lambda a,b: all(torch.equal(x,y) for x,y in zip(a,b))
assert verify(base,ok), "checkpoint replay differs from eager"
assert torch.equal(base[0],bad[0]), "forward control mismatch"
assert not torch.equal(base[1],bad[1]), "negative control inconclusive"
print("loss",base[0].item())
print("matched gradient entries",torch.equal(base[1],ok[1]))
print("matched next random draws",torch.equal(base[2],ok[2]))
print("unpreserved gradient differing entries",
      int((base[1]!=bad[1]).sum()))
```

To run on the local approved CPU environment, or separately inside a small GPU allocation:

```bash
python recompute_mask.py --device cpu
# Only inside an approved GPU allocation, to qualify that device:
python recompute_mask.py --device cuda
```

The expected decision conditions are a matching eager and preserved triple, identical initial forward loss in the negative control, and at least one differing gradient entry in that negative control. There are no claimed measured PyTorch losses, gradient mismatch counts or GPU memory numbers here. Make a failed negative control inconclusive until the instrumentation is diagnosed; an insensitive test is not evidence of correct replay. These tests use integer-valued products representable in the selected FP32 ranges, so equality is an appropriate smoke invariant for a given device and environment. A larger real model needs calibrated tolerances and independent gradient norms or application-specific validation; the CPU and GPU random algorithms themselves need not generate identical masks.

Inspect APIs that generate their own random values, such as explicit per-rank generators or data-loader transformations, separately. The above test does not combine random operations from several device types or examine framework-supported device inference for custom tensor wrappers. To extend it, bind the same per-rank inputs and record seeds, generator identities and placement. Never assume a rank's RNG stream is identical to another rank's.

## Turn a correctness probe into a memory-capacity acceptance trial

Use a representative fixed training microbatch, sequence length or scientific sample geometry, model initial weights, optimizer state and precision contract. Keep numerical options, process count, communication topology, input order and accumulation schedule constant. Compare activation checkpoints on and off, with the region boundaries explicitly recorded. Compare the same applied optimizer-step count rather than raw attempted microbatches. A checkpointed region can change the ordering and timing of recomputation; the rest of the graph and the distributed communication path may overlap differently. Measure the real job and do not infer an exact memory reduction from activation shape arithmetic.

Start each variant in a fresh process, and include an insured staging memory budget suitable for the smaller test rather than intentionally oversubscribing a node. After identical warm-up and before the measured window, reset peak-memory counters in the intended framework where supported; record both allocated and reserved peaks and independent device/process memory observations. Obtain end-to-end completed step time with synchronization at measurement boundaries and inspect the measured additional forward operations. Record failures, OOMs, and successful optimizer applications in the same acceptance ledger. Compare repeated trials; if precision, solver behavior, model output or gradient validity diverges, hold the speed and memory result out of the comparison.

A meaningful benefit is a configuration that maintains valid training semantics under the required workload and fits the intended resource boundary. More microbatches per hour with a different stochastic objective cannot be justified by the lower peak alone. Distinguish the cost of stashing RNG state from additional model forward computation, larger feasible batches, or reduced cross-rank communication. Checkpointing may make a larger batch possible but comparing it directly against a different batch changes the learning experiment. Validate the original batch in both modes first.

## Deployment and rollback

Changing checkpoint boundaries or disabling RNG preservation is an application release change, not merely a memory tuning knob. Gate admission on numerical replay, stable generator state where that is expected, the target completion criteria and measured memory headroom; preserve trial artifacts without storing confidential tensors or user identifiers. If an optimized implementation fails, restore the checked checkpoint-region configuration or eager baseline and resume a clean training process from a verified **persistent** model/optimizer state if appropriate. Do not reuse a contaminated partially applied update. For comparison reruns use identical input order, known process states and workload revision. No shared scheduler or cluster policy changes are required for these local tests.

Related: [PyTorch FSDP all-gather residency](/writing/pytorch-fsdp-allgather-residency-acceptance/), [PyTorch DDP accumulation weighting](/writing/pytorch-ddp-accumulation-weighted-token-contract/), and [PyTorch applied-update accounting](/writing/pytorch-amp-applied-update-accounting/).

Related engineering method: [Qualify PyTorch saved-tensor offload and restoration for backward](/writing/pytorch-autograd-saved-tensor-offload-qualification/).
