---
layout: post
title: 'Numba prange: test thread scaling without introducing races'
seo_title: Numba prange Correctness and CPU Thread Scaling
description: Validate an independent numerical loop before CPU thread scaling in Numba,
  including diagnostics, compilation, and result checks.
summary: Use a bounded stencil fixture and independent NumPy reference to verify legal
  parallel work before timing.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numba-prange-race-correctness-thread-scaling/
tags:
- Numba
- Python
- CPU
- OpenMP
- Benchmarking
content_type: How-to
domain: HPC application performance
application: Numba
app_family: scientific-computing
---

Automatic parallelization is useful only when a loop is legal to execute concurrently and the result remains within the scientific error contract. An apparent speedup can result from a race, from omitting part of the work, or from measuring a warmed JIT kernel against an interpreter path. Start with a deterministic loop whose data dependencies are clear.

This runbook is based on [Numba's parallel loop documentation](https://numba.readthedocs.io/en/stable/user/parallel.html) and [threading-layer configuration](https://numba.readthedocs.io/en/stable/user/threading-layer.html). The fixture uses independent output elements and a separate NumPy reference. It was run locally with Numba 0.61.2, NumPy 2.2.6 and the TBB threading layer: all eight validations per process passed with 1 and 2 Numba threads at 1,000,000 elements. These are correctness smoke results only; no cluster performance is claimed.

## Set a clear CPU contract

Use a dedicated, scheduler-approved allocation. Count the physical cores available in the CPU mask rather than assuming the host's advertised logical cores are all available. Set NUMBA_NUM_THREADS before import to cap the Numba worker pool and set native BLAS/OpenMP limits appropriate for any other operations in the workflow. Setting an OpenMP variable alone does not establish Numba's own thread count.

Freeze input size, dtype, compiler package versions, backend, CPU placement and any fast-math setting. The fixture below does not enable fast-math. Do not use intentionally racy code as the performance reference.

## Implement an independent stencil

Save the following as `stencil.py`. The first and last positions are assigned explicitly; every iteration of the loop writes only its own output slot and reads an immutable input array. The test checks the complete output, not just a checksum.

```python
import sys
import time
import numpy as np
import numba
from numba import njit, prange

@njit(parallel=True)
def stencil(x):
    y = np.empty_like(x)
    y[0], y[-1] = x[0], x[-1]
    for i in prange(1, x.size - 1):
        y[i] = .25*x[i-1] + .5*x[i] + .25*x[i+1]
    return y

n = int(sys.argv[1])
if not 3 <= n <= 4_000_000:
    raise ValueError("choose 3 through 4000000 elements")
x = np.random.default_rng(12).random(n)
expected = x.copy()
expected[1:-1] = .25*x[:-2] + .5*x[1:-1] + .25*x[2:]
np.testing.assert_allclose(stencil(x), expected, atol=1e-14, rtol=1e-14)
print(numba.__version__, numba.threading_layer(), numba.get_num_threads())
stencil.parallel_diagnostics(level=2)
times = []
for _ in range(7):
    start = time.perf_counter()
    actual = stencil(x)
    times.append(time.perf_counter() - start)
    np.testing.assert_allclose(actual, expected, atol=1e-14, rtol=1e-14)
print("accepted", n, "median_seconds", np.median(times))
```

```bash
NUMBA_NUM_THREADS=1 python stencil.py 1000000
NUMBA_NUM_THREADS=2 python stencil.py 1000000
```

The commands are an isolated CPU fixture; never interpret local correctness as an HPC-node performance measurement. Do not use two threads in a one-core allocation.

## Interpret the result and diagnostics

Look for the parallel diagnostics identifying the intended loop and the actual runtime thread count for each run. The first call both compiles and executes the function. The timed calls include fresh output allocation but exclude validation and compilation; report the first-call wall time separately if startup matters. A real memory-bound stencil may saturate bandwidth with fewer threads than it has cores, especially if the input and output are large enough to exceed last-level cache.

Repeat with several sizes and examine the median and spread for each, holding the CPU binding and memory configuration fixed. For nested workloads, account for all active ranks, processes and thread pools. Reject a parallel result that changes a boundary value, races on a shared element or violates an accuracy threshold; even deterministic wrong results are wrong.

## Extend to the real pipeline

For a production loop with indirect indexing, histogram increments or a shared accumulator, demonstrate the absence of cross-iteration writes or use an explicitly supported reduction. Do not assume Numba's compiler detects every race. First inspect the domain-specific mathematical results, then compare throughput per allocated core-hour, memory headroom and startup amortization. Maintain the validated serial or prior compiled implementation as rollback and see [OpenMP thread placement acceptance](/writing/openmp-thread-placement-oversubscription-acceptance/) for the underlying allocation checks.
