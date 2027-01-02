---
layout: "post"
title: "Qualify cuBLASLt algorithms across views and workspace budgets"
seo_title: "cuBLASLt: qualify algorithm alignment and workspace"
description: "Validate cuBLASLt heuristic candidates against real tensor alignment, workspace limits, descriptors and numerical results before reusing a tuned matrix product."
summary: "Separate heuristic selection from invocation legality and accepted results when changing GPU allocation, tensor slices or concurrency."
date: "2027-01-02T05:38:44-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cublaslt-algorithm-alignment-workspace-qualification/"
tags: ["CUDA", "cuBLASLt", "GPU Memory", "Dense Linear Algebra"]
content_type: "Technical guide"
domain: "Accelerated library qualification"
reference_topics: ["accelerators", "benchmarking", "software-environments", "ai-inference"]
---

A transformer projection, simulation ensemble or reduced-order model can depend on a tuned matrix product that was chosen for a particular set of descriptors. A new allocator, submatrix view or deployment budget may preserve the same visible matrix dimensions while changing the conditions that made the selected kernel usable. An implementation that records only matrix dimensions and the winning algorithm can fail to execute, or quietly exercise a different algorithm under load. The GPU purchase then appears to offer capacity that is unavailable in the deployed shape and workspace distribution.

This guide is pinned to the [CUDA 12.8.1 cuBLAS documentation](https://docs.nvidia.com/cuda/archive/12.8.1/cublas/index.html), particularly the cuBLASLt preference attributes, heuristic result, algorithm check and matmul entry points. Verify the linked cuBLAS version against the selected host toolkit and the actual runtime library. The local fixture below checks exact integer arithmetic and a fictional eligibility policy, not library internals or measured GPU performance. No CUDA execution is claimed here.

## Define the matrix product and its eligible representation

At a logical level the operation is D = alpha op(A) op(B) + beta C, optionally extended by an epilogue. The four matrix descriptors describe separate layouts, not just dimensions: element types, order, leading dimensions, batching and strides if used. Operation descriptors determine transposition, compute and scale types, pointer mode, epilogue and other semantics. Retain all of those properties when generating, testing and caching candidates. A shape is necessary but nowhere near sufficient to identify the operation.

The candidate set changes with preferences. In the cited documentation, `cublasLtMatmulAlgoGetHeuristic` takes the operation and layout descriptors and a preference object, returning up to a requested number of heuristic results. Inspect the returned count and each candidate's state and required workspace size; a successful function return does not promise that every requested slot is a viable result. A candidate's ranking is not our measured latency. Workspace size is a requirement of the returned configuration, not the size of the operands themselves.

The preferences include a maximum allowed workspace and minimum buffer alignment attributes for A, B, C and D. The default maximum workspace is zero, and the documented default minimum alignment for the four matrix buffers is 256 bytes. Supplying a larger alignment than the actual tensor address can admit candidates whose access requirements are not satisfied in production. Reducing alignment can exclude candidates. A base allocation aligned to 256 bytes does not imply that a sliced view at base plus four bytes shares that alignment.

A production descriptor also needs a length and provenance check. Verify that every referenced matrix location lies within its owning allocation; for strided batches check the last batch extent as well as the first. Check any intentional C/D aliasing against the supported operation rather than assuming that a valid standalone descriptor permits arbitrary aliasing with another tensor. Alignment of the workspace pointer and its lifetime must satisfy the library's documented requirements too. The simple fixture exercises a subset of these concerns, not a complete API validator.

| Gate | Evidence retained |
|---|---|
| Semantics | Full descriptors, alpha/beta representation, epilogue, precision, expected answer |
| Representation | Device, buffer origin, in-allocation extent, alignment of actual pointers |
| Candidate | Library version, returned configuration and state, queried preferences |
| Resources | Candidate workspace bytes, allocated usable bytes and owner until completion |
| Execution | Matmul return, asynchronous completion, output checks and timing policy |

## Execute a local eligibility negative control

Save the following as `lt_gate.py`. Three fictional candidate classes have deliberately different alignment and memory requirements. They are not NVIDIA algorithm IDs, and the sizes are chosen solely to make the rule observable. The list preserves an arbitrary rank solely to demonstrate candidate filtering. The second part computes an asymmetric rectangular multiplication with nonzero beta, which exposes a mathematical mistake that an all-ones square multiplication could miss.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Plan:
    name: str
    alignment: int
    workspace: int

# Fictional requirements, not cuBLASLt algorithm IDs.
plans = [Plan("fast", 256, 8192), Plan("small", 16, 2048),
         Plan("plain", 4, 0)]

def eligible(p, ptrs, budget):
    return (all(a % p.alignment == 0 for a in ptrs)
            and p.workspace <= budget)

ptrs = [0x100000, 0x200000, 0x300000, 0x400000]
for name, shift, budget, want in [
    ("base", 0, 8192, ["fast", "small", "plain"]),
    ("view", 16, 8192, ["small", "plain"]),
    ("tight", 16, 1024, ["plain"]),
    ("scalar-view", 4, 8192, ["plain"]),
]:
    xs = [ptrs[0]+shift, *ptrs[1:]]
    got = [p.name for p in plans if eligible(p, xs, budget)]
    assert got == want
    print(name, ",".join(got))

# Exact integer arithmetic; FP execution is not simulated.
a = [[2, -1, 3], [0, 4, -2]]
b = [[5, 1], [3, -3], [2, 4]]
c = [[2, -2], [1, 3]]
d = [[2*sum(a[i][k]*b[k][j] for k in range(3))-c[i][j]
      for j in range(2)] for i in range(2)]
assert d == [[24, 36], [15, -43]]
print("reference D =", d)
```

```console
$ python lt_gate.py
base fast,small,plain
view small,plain
tight plain
scalar-view plain
reference D = [[24, 36], [15, -43]]
```

The same left operand base alignment supports the fictional fast candidate; shifting it by sixteen bytes excludes that candidate without changing any shape. A separate tighter budget excludes the remaining workspace-using plan. Shifting by four bytes exercises a minimum-alignment class. The arithmetic prints an independent reference result, but the model cannot show which cuBLASLt candidate is actually selected for these descriptors. The numerical contract is exact for the chosen integers; in floating-point training or scientific data, decide precision-dependent tolerances with the owner before timing.

A substantive native harness should include a shape whose layout has a nontrivial leading dimension, one transposed rectangular case, batches with distinct values if applicable, a nonzero-beta case and the real epilogue if one is intended. A set of fixed random seeds and edge magnitudes broadens coverage, but a failed result still requires recording the specific descriptor and buffer combination that caused it.

## Run an isolated target acceptance procedure

The following are implementation steps, not a performed GPU benchmark. Reserve a single supported GPU with the usual test account in an isolated development or acceptance queue. Verify the runtime library version actually loaded, driver, device model, compute capability, free workspace budget at the workload boundary and application configuration hash. Do not change system GPU settings or interfere with another workload. Allocate and initialize bounded private buffers and one explicitly owned stream. Build a small native harness against the exact installed headers and library.

First construct the workload's operation descriptor and matrix layout descriptors from the same code that will construct them in production. Record the logical shape separately from physical layout; make every leading dimension and stride visible in the evidence ledger. Populate the permitted minimum alignment in bytes from the effective pointers (including slice offsets and each applicable batch alignment, conservatively choose the lower alignment if requests differ) and set the maximum workspace preference using the documented attribute and size for the installed release. Create or obtain the corresponding workspace allocation and verify its address, usable capacity and disjoint ownership.

Call the heuristic function once for each permitted configuration cohort. Retain returned statuses and count, and construct the candidate list only from results with successful state and sufficient actual capacity. If the list is empty, stop that cohort with an explicit diagnostic; do not report timeout or silently pretend the cached plan is still admitted. The cuBLASLt algorithm check API can test compatibility of descriptors for a particular algorithm configuration and return resource data. The documentation explicitly warns that a successful check does not guarantee execution when matrix buffers are incorrectly aligned. The check is a descriptor-level gate, not a proof of invocation legality.

For each surviving candidate issue an actual `cublasLtMatmul` with the verified pointers, actual alpha and beta according to pointer mode, allotted workspace and stream. Check return status and complete an appropriate stream synchronization before using the output or recycling temporary storage. Use a CPU double-precision reference where appropriate for the selected compute and epilogue types; start with bounded exactly representable integers, then add conditioned floating-point cases with a preregistered tolerance and report the absolute and relative error norm. Restore C on each iteration if the output aliases it; otherwise changing an input between runs invalidates agreement and timing. Verify padding and surrounding sentinels only where they are legitimate untouched regions.

Repeat the positive test at each supported alignment tier using valid suballocations and valid descriptors. Re-run the heuristic search at reduced workspace limits rather than launching a knowingly incompatible candidate. Use the local fixture as the rejection-path control. A target runtime error should end the trial and preserve diagnostics, not trigger an uncontrolled series of increasingly incompatible launches on the worker.

## Measure accepted candidates rather than heuristic rank

Freeze the input distribution and acceptance rule before comparing timing. Warm up context creation, algorithm selection and buffer setup separately from steady product execution, and report those costs if they lie on a request's critical path. A stream event interval can measure kernel-region elapsed time; measure request completion from arrival independently if host preparation, shared queue delay or buffer packing matters. Use equal repetition counts, matched run ordering and independent completion checks. A candidate that is fast on contiguous inputs but rejected on the majority of offset views is not the service's capacity baseline.

Test realistic concurrency with separately owned stream workspaces. A heuristic fit against one stream's available bytes says nothing about whether concurrent requests can each obtain those bytes. Report admitted simultaneous products and aggregate bytes needed at peak concurrent lifetime. Keep the ledger for the zero-workspace fallback and one constrained-workspace variant, plus the tuned path, with the same precision and output acceptance rule. Do not count a fallback at a different precision as an equivalent result unless its correctness policy permits it.

Treat a candidate cache as release-scoped: invalidate on relevant library, architecture, descriptor, alignment, workspace and concurrent-lifetime changes. A conservative fallback is a freshly validated algorithm for the smaller legal alignment and workspace cohort, not an arbitrary attempt to execute an unsupported plan. Drain the isolated test stream before releasing buffers and destroy the temporary descriptors and handles. Promote the new plan only after the representative request cohort passes the numerical, resource and latency gates; otherwise retain the previous validated library/configuration and its baseline results. Do not claim that workspace reduces latency on every product; the target measurements resolve that.

Related architecture checks: [cuBLAS scalar pointer-mode ownership](/writing/cublas-pointer-mode-scalar-lifetime-acceptance/) and [CUDA pitched-memory layout](/writing/cuda-pitched-memory-rectangle-qualification/). The former addresses another lifetime boundary while the latter separates visible dimensions from physical allocation stride.

Related engineering method: [cuSOLVER batched Cholesky: accept matrices, not just a successful call](/writing/cusolver-batched-cholesky-matrix-admission/).
