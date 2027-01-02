---
layout: post
title: "Qualify PyTorch attention backends with rectangular causal masks"
seo_title: "PyTorch SDPA: Test Rectangular Causal Masks and Fused Backend Correctness"
description: "Use position-aware known answers, padded masks and explicit backend controls to accept attention kernels before comparing AI inference throughput."
summary: "Distinguish GPU attention speed from changed causal alignment, mask polarity and backend fallback."
date: "2027-01-01T19:31:30-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pytorch-sdpa-rectangular-mask-backend-qualification/
tags: [AI Infrastructure, PyTorch, Attention, GPUs, Inference, Benchmarking]
content_type: Technical guide
domain: AI serving architecture
reference_topics: [ai-inference, ai-training, accelerators, software-environments, benchmarking, reliability]
---

Attention kernel benchmarks often use square inputs: a sequence attends to itself, and query and key positions begin at the same offset. An autoregressive inference service may instead process a short query suffix against a larger resident key/value sequence. A triangular mask constructed using only the query row number can then select the wrong part of a valid cache without any shape errors. If the proposed faster kernel also chooses a different backend or precision, an aggregate speed result can conceal the correctness regression.

This guide targets [PyTorch 2.9 scaled dot product attention (SDPA)](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html) and a CUDA device. The documentation defines the rectangular form of `is_causal=True` as upper-left aligned, specifies boolean mask semantics as true for participating elements, and makes dropout an explicit probability. It also describes input-dependent automatic backend selection. The backend controls in [sdpa_kernel](https://docs.pytorch.org/docs/2.9/generated/torch.nn.attention.sdpa_kernel.html) are beta interfaces in that release; inspect the installed implementation and support before adopting this recipe. A local NumPy CPU oracle below actually ran. No PyTorch or accelerator kernel execution, serving throughput or hardware comparison was measured here.

## The position contract precedes the backend contract

For scaled dot product attention, a score at row i and column j is the query-key dot product divided by the square root of head dimension, followed by mask bias and softmax across keys. A causal query at absolute position p may see keys at positions no later than p, subject to the model's padding, window and other restrictions. With a single zero-based contiguous cache containing S tokens, a query suffix of length L starts at position S-L if those last L keys are included in the cache. For that specific layout, row i can see keys j <= S-L+i.

When L=S both upper-left and suffix alignment give the same mask. When L=2 and S=5, they differ:

| Query row and absolute position | Upper-left permitted keys | Suffix permitted keys |
|---|---|---|
| 0 at position 3 | 0 | 0–3 |
| 1 at position 4 | 0–1 | 0–4 |

This is a testable distinction, not an argument that every service must use the suffix rule. Prefix-only queries, paged layouts, batching with offset caches, sliding windows, padding and a not-yet-appended current token have different position mappings. Capture actual logical query and key positions from the caller and construct the correct admissibility relation. For an explicit SDPA boolean mask, true means include a key (do not reuse a general attention padding mask without checking its convention). Do not set both an explicit mask and `is_causal=True` in this version. Use zero dropout for inference independently of the model's evaluation mode; the functional API can still apply a nonzero supplied dropout probability.

## Independent reference and negative controls

In a zero-score fixture, softmax weights are uniform over permitted keys. Give the five keys distinguishable values 10 through 50. Then the expected suffix result in the first two rows is 25 and 30. The intentionally wrong upper-left result is 10 and 15. This remains interpretable without loading any model or relying on a particular fused kernel. The following reference ran locally using NumPy float64. It also checks an inverted boolean mask for a nonempty row; fully masked rows are excluded from this minimal reference and should have their own explicit behavioral contract.

```python
import numpy as np
def attn(q,k,v,mask):
    z = q @ k.T / np.sqrt(q.shape[-1])
    assert mask.shape == z.shape and mask.any(axis=1).all()
    z = np.where(mask,z,-np.inf)
    w = np.exp(z - z.max(axis=1,keepdims=True))
    w /= w.sum(axis=1,keepdims=True)
    return w @ v
L,S,D = 2,5,64
q,k = np.zeros((L,D)),np.zeros((S,D))
v = np.repeat(np.arange(10.,60.,10.)[:,None],D,axis=1)
upper = np.arange(S)[None,:] <= np.arange(L)[:,None]
suffix = np.arange(S)[None,:] <= (S-L+np.arange(L))[:,None]
a,b = attn(q,k,v,upper),attn(q,k,v,suffix)
print(f"NumPy {np.__version__}; upper={a[:,0].tolist()}; suffix={b[:,0].tolist()}")
assert np.allclose(a[:,0],[10,15])
assert np.allclose(b[:,0],[25,30])
bad = np.logical_not(suffix[:1])
assert bad.any()
print("inverted mask first row:", attn(q[:1],k,v,bad)[0,0])
assert attn(q[:1],k,v,bad)[0,0] == 50
```

Executed locally January 1, 2027 (ET):

```console
$ python attention_oracle.py
NumPy 2.3.5; upper=[10.0, 15.0]; suffix=[25.0, 30.0]
inverted mask first row: 50.0
```

All entries of each head are the same in this known-answer test by design. A general regression suite needs independently varying data across batch, head, query, key and value axes. Include a masked sentinel value whose alteration must leave all affected output rows unchanged, plus a permitted sentinel whose alteration must change them. A mask with the wrong broadcast dimension can pass a uniform two-head fixture while mixing up batches in production.

## GPU staging qualification

In an isolated job with exactly the intended visible NVIDIA device set, pin PyTorch 2.9.x and confirm the supported CUDA driver and build. Do not install or change GPU software on a production node. Use a private temporary directory and a short timeout. The documented test below uses fp16 tensors on one visible GPU. It attempts a forced backend separately from the automatic dispatcher, with the math implementation as an independent targeted PyTorch baseline. It checks all output entries, not just output shapes. Change no backend globally; the context manager scopes the choice.

```python
import torch
import torch.nn.functional as F
from torch.nn.attention import SDPBackend, sdpa_kernel

assert torch.__version__.split("+")[0].startswith("2.9.")
assert torch.cuda.is_available()
print(torch.__version__, torch.version.cuda,
      torch.cuda.get_device_name(0))
dev = "cuda:0"
q = torch.zeros((1,2,2,64), device=dev, dtype=torch.float16)
k = torch.zeros((1,2,5,64), device=dev, dtype=q.dtype)
v = (torch.arange(1,6,device=dev,dtype=q.dtype)*10
     ).view(1,1,5,1).expand(1,2,5,64).contiguous()
mask = torch.arange(5,device=dev)[None,:] <= (
       torch.arange(2,device=dev)[:,None]+3)
want = torch.tensor([25.,30.],device=dev).view(1,1,2,1)
want = want.expand_as(q)
def check(label, y, expected):
    torch.cuda.synchronize()
    torch.testing.assert_close(y.float(), expected.float(),
                               rtol=0, atol=0.05)
    print(label, "PASS")
with sdpa_kernel(SDPBackend.MATH):
    check("math suffix",
          F.scaled_dot_product_attention(q,k,v,attn_mask=mask,dropout_p=0.),
          want)
    upper = torch.tensor([10.,15.],device=dev).view(1,1,2,1).expand_as(q)
    check("math upper-left",
          F.scaled_dot_product_attention(q,k,v,is_causal=True,dropout_p=0.),
          upper)
check("automatic suffix",
      F.scaled_dot_product_attention(q,k,v,attn_mask=mask,dropout_p=0.),
      want)
import os
mode = os.environ.get("MODE","reference")
if mode != "reference":
    backend = {"flash": SDPBackend.FLASH_ATTENTION,
               "efficient": SDPBackend.EFFICIENT_ATTENTION}[mode]
    with sdpa_kernel(backend):
        y = F.scaled_dot_product_attention(
            q,k,v,attn_mask=mask,dropout_p=0.)
        torch.cuda.synchronize()
    check(str(backend), y, want)
```

Save as `sdpa_qualify.py`. In a fresh private process for each case, run the following separately and preserve each exit status and error diagnostic:

```bash
MODE=reference python sdpa_qualify.py
MODE=flash python sdpa_qualify.py
MODE=efficient python sdpa_qualify.py
```

The tolerance is part of this simple fixture, not a universal numerical standard. The forced backend may reject this mask or input geometry. Record it as unqualified for that cell rather than silently calling a fallback a fused result. If a real CUDA execution error occurs, terminate that staging process and diagnose the error before any further comparisons; a caught Python exception is not evidence that its device context is healthy. A forced successful test is one supported input, not all possible inputs. Re-run independent cases in separate fresh processes when isolating unsupported kernels.

Next build a geometry manifest with requested batch and head counts, L and S distributions, head dimension, mask type, actual strides, dtype, cache layout, and whether grouped-query attention is used. Grouped-query attention requires separate head-mapping validation. PyTorch's versioned documentation cautions that fused floating-point implementations can yield different numerical results. Compare against a higher-precision reference built from the same represented inputs, not random fresh inputs or an unquantized model. Predeclare per-element absolute error, a norm-relative tolerance, an output finite-value check, and downstream task or fixed greedy-token regression criteria appropriate to the model. Avoid claiming bitwise equality across permitted fused arithmetic.

## Benchmark only qualified cells

After passing correctness, repeat the incumbent and intended backend using identical workload traces and active cache state. Time a warmed, synchronized test interval using appropriate device timing for the isolated kernel and completed-request time for the actual service. Kernel time does not include dispatch, mask materialization, transfers or cache handling. A single fallback in a hot rectangular shape class can dominate request latency while a square microbenchmark appears excellent. Profile the selected operations with the installed version's tooling; the auto-dispatch result alone does not identify its actual backend. Document unsupported cells and qualification scope, and report throughput and tails separately by shape class.

Use a configuration gate that rejects any newly unsupported or incorrect geometry in the promised service envelope. If a forced backend cannot implement a required mask, retain the previously qualified automatic or mathematical route for that cohort and retest its service-level objective. To roll back, restore the incumbent version/configuration in the replacement deployment rather than toggling backend settings in an active process. Neither an acceleration claim nor an accelerator purchase recommendation is supportable until the correctly admitted real request population is measured.

Related methods: [inference goodput by service class](/writing/audit-inference-goodput-by-service-class/), [vLLM chunked-prefill token budgets](/writing/vllm-chunked-prefill-token-budget-qualification/) and [chat token contracts](/writing/transformers-chat-token-contract-acceptance/). This article concerns the attention calculation's position and mask semantics, not tokenization or scheduler policy.
