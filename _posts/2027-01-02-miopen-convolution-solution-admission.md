---
layout: "post"
title: "Qualify MIOpen convolution solutions before cache reuse"
seo_title: "AMD MIOpen Convolution: Find, Immediate Mode and Cache Qualification"
description: "Test convolution solution selection, first-use compilation, workspace limits and numerical agreement with ROCm 6.4.2 MIOpen documentation."
summary: "Separate solution discovery, compilation, workspace admission and numerical verification when moving an AMD GPU inference service between builds or worker pools."
date: "2027-01-02T03:31:25-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/miopen-convolution-solution-admission/"
tags: ["AMD", "ROCm", "MIOpen", "Convolution", "AI Infrastructure"]
content_type: "Technical guide"
domain: "Accelerator libraries"
reference_topics: ["accelerators", "ai-inference", "parallel-programming", "hardware", "benchmarking", "reliability"]
---

An inference fleet that uses convolutions may have an attractive warmed-up benchmark and still miss its response-time target after a software rollout. One reason is that MIOpen's algorithm discovery and first-use compilation are different work from evaluating a convolution. Another is that choosing a candidate under a generous workspace budget does not establish that the candidate fits a replica serving simultaneous requests. If an application stores a solution ID and assumes it is a transferable capacity certificate, it can carry the wrong guarantee into the next deployment.

Here the software scope is the MIOpen documentation included in [ROCm 6.4.2: using the find APIs and immediate mode](https://rocm.docs.amd.com/projects/MIOpen/en/docs-6.4.2/how-to/find-and-immediate.html) and its [convolution API reference](https://rocm.docs.amd.com/projects/MIOpen/en/docs-6.4.2/doxygen/html/group__convolutions.html). Check that this matches the installed library and the approved AMD GPU/driver combination before using any API. This is a native qualification plan plus an executed deterministic host fixture; no MIOpen runtime or GPU was benchmarked.

## Understand what the two selection paths establish

In the find workflow, create tensor and convolution descriptors, query workspace and use the find routine. The documented forward call sequence uses `miopenConvolutionForwardGetWorkSpaceSize` followed by `miopenFindConvolutionForwardAlgorithm`, with count and performance results. The returned performance entries describe candidate algorithms including timing and workspace. The find call may compile and benchmark solvers and is inherently expensive. It caches results on disk; a repeated startup does not necessarily exercise the same path as a new worker.

The immediate-mode path can avoid the costly find call by requesting suitable solutions through `miopenConvolutionForwardGetSolutionCount` and `miopenConvolutionForwardGetSolution`, which returns solution IDs and workspace requirements. Given a candidate, `miopenConvolutionForwardGetSolutionWorkspaceSize` provides the workspace requirement for that solution. `miopenConvolutionForwardCompileSolution` is an optional precompilation step; `miopenConvolutionForwardImmediate` launches the selected solution. The first launch may incur compilation if the kernel is not cached.

The documentation also explains that a FindDb miss can invoke a heuristic fallback depending on the build configuration and applicability. It is not equivalent to measuring the candidate on the deployed worker. An architect should record whether observed results originated from a current find run, a warm database hit or an immediate fallback, to the extent the approved diagnostic process exposes that information. Unknown provenance stays unknown. Do not infer a cache hit solely from a fast startup. The documentation describes multiple find modes, including NORMAL, FAST and DYNAMIC_HYBRID, with different discovery costs and potential performance consequences. For a deliberately full find qualification explicitly set `MIOPEN_FIND_MODE=NORMAL` in the isolated test process rather than depend on an assumed default. A real startup policy can use a different mode only after being measured on the relevant build.

| Record | Required identity |
|---|---|
| Library stack | MIOpen build, ROCm version, driver and compiler |
| Device | Architecture, actual deployed device, process visibility |
| Descriptor tuple | Input/output/weight dimensions, strides, types, padding, dilation, groups and mode |
| Selection | Find mode or immediate mode, candidate ID or algorithm, source of evidence |
| Resources | Actual workspace bytes, simultaneous reservations, tensor and runtime headroom |
| Correctness | Independent reference output, error metric, tolerances and fixture version |

The above is an application admission key, not a claim about MIOpen's internal cache implementation. It deliberately refuses to accept an old result after identity changes.

## Screen workspace selection before measuring convolutions

Save as `solution_policy.py`. Inputs are synthetic workspace units and ranking positions, not bytes or measurements from any AMD GPU. The fixture exercises exact-key selection and unequal candidate workspaces under concurrency. A candidate must have independently supplied correctness approval; its rank alone is not sufficient.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Candidate:
    name: str
    workspace: int
    rank: int
    correct: bool

def admit(actual_key, tested_key, candidates, capacity, reserved, lanes):
    if actual_key != tested_key or lanes < 1 or reserved > capacity:
        raise ValueError("unqualified identity or budget")
    viable = [c for c in candidates
              if c.correct and c.workspace * lanes <= capacity - reserved]
    if not viable:
        raise ValueError("no qualified solution")
    return min(viable, key=lambda c: c.rank)

key = ("build-A", "device-A", "NCHW-F32-odd", "groups=1")
choices = [Candidate("fast", 80, 1, True),
           Candidate("small", 36, 2, True),
           Candidate("bad", 1, 0, False)]
for lanes, expected in [(1, "fast"), (2, "small")]:
    chosen = admit(key, key, choices, 120, 20, lanes)
    assert chosen.name == expected
    print(f"lanes={lanes} admitted={chosen.name}")
for changed, lanes in [(("build-B", *key[1:]), 1), (key, 3)]:
    try:
        admit(changed, key, choices, 120, 20, lanes)
    except ValueError:
        pass
    else:
        raise AssertionError("admission should fail")
print("PASS: identity and capacity gates")
```

The local Python 3 fixture produced this stdout:

```console
$ python solution_policy.py
lanes=1 admitted=fast
lanes=2 admitted=small
PASS: identity and capacity gates
```

This simple bound uses independent equal workspaces per lane. It neither models GPU allocation behavior nor proves that every candidate can execute concurrently. Actual device allocations, transient staging and library workspace lifetimes must be observed separately. If concurrent operations share an arena, require a proven scheduling/lifetime contract; never assume an overlapping workspace is safe.

## Reproduce the native decision in a bounded lab

Use a nonproduction worker with reserved device memory, a finite timeout and access to a known-compatible MIOpen build. Save compiler and library versions, API status codes and complete tensor descriptors. Choose a forward FP32 convolution with manageable input and filter dimensions, including a nontrivial stride or padding configuration and dimensions that exercise tails. Add grouped convolution only if supported for the actual selected descriptors and library build, reporting it as a separate case.

Generate deterministic input and weight values whose expected values vary across spatial coordinates and channels. Compute a CPU reference using explicit nested loops for the small test. Confirm the library's convolution mode and reference semantics agree (including orientation, padding, stride and dilation). Compare every output element using predetermined absolute and relative tolerances and reject unexpected nonfinite values. A constant tensor or all-zero filter can hide a layout error.

Create a fresh test process and an approved isolated cache environment rather than delete a shared cache. Query and allocate the documented find workspace; execute the full find routine for this case if the bounded memory limit permits. Record elapsed wall time, returned candidate data and correctness for the chosen supported algorithm. The query and candidate's workspace must be respected, with explicit byte counts and checked allocation/API status. A budget that cannot accommodate the discovery procedure is an explicit qualification blocker, not evidence that a solution is invalid.

Separately, enumerate immediate-mode candidates from the same descriptor tuple. Check returned count against allocated result-array capacity, query the chosen ID's exact workspace, and perform first-use execution with documented arguments. In a separate fresh process, explicitly precompile a supported solution using the compile call before the first inference; identify compilation as its own stage rather than subtracting it silently. Run repeat trials after warmup, timing synchronized completion as well as host-visible wall clock, and record any diagnostic evidence regarding lookup or fallback. Do not label an environment genuinely cold unless the cache state was controlled and verified.

Keep the output correctness gate before comparing latency. Include one test with source-equivalent additional lane reservations and independent workspace buffers to evaluate concurrent replica pressure. Repeat with the actual production model's representative shapes under a finite memory/runtime budget before admitting it; a tiny correctness case alone cannot proxy real convolution performance.

## Define the rollback and business gate

A deployment should distinguish one-time solution discovery, optional compilation, first request after readiness and warm request execution. Report discovery cost and warm performance separately alongside peak workspace, allocation failures and correct result rate. When evaluating procurement capacity, compare equivalent correct model outputs and concurrency bounds, not the candidate at the top of a performance array under one descriptor and one warm cache state.

Reject a candidate whose validated workspace does not fit the service budget, or whose correctness/reference agreement fails, even if its selection rank is favorable. A new build, changed descriptor or worker architecture triggers requalification. On failure, stop admission for the changed pool, preserve its diagnostics and remove the affected process after its outstanding operations are complete; revert to the previously validated build or reduce concurrency to the previously proven level. Do not edit production cache databases or use undocumented workspace tricks to make the run fit.

The related [rocBLAS strided batch layout guide](/writing/rocblas-strided-batch-layout-acceptance/) deals with a different library's descriptor and offset risks. The [GPU clock-event triage guide](/writing/gpu-clock-event-triage/) provides complementary evidence when cold and warm timings differ across otherwise identical workers.

## Primary sources

- AMD: [Find APIs and immediate mode, ROCm 6.4.2](https://rocm.docs.amd.com/projects/MIOpen/en/docs-6.4.2/how-to/find-and-immediate.html).
- AMD: [Convolution functions, ROCm 6.4.2 MIOpen API](https://rocm.docs.amd.com/projects/MIOpen/en/docs-6.4.2/doxygen/html/group__convolutions.html).
