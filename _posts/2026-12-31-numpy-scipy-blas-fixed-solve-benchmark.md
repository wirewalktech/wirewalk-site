---
layout: post
title: "Benchmark NumPy and SciPy BLAS threads with a fixed linear solve"
seo_title: "NumPy SciPy BLAS Optimization: CPU Threads and Solver Benchmark"
description: "Use threadpoolctl to compare native BLAS thread limits, solve a known-answer SPD matrix, validate residuals, and select HPC process geometry."
summary: "A fixed-size dense solve checks runtime BLAS limits and numerical accuracy before comparing CPU configurations."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-scipy-blas-fixed-solve-benchmark/
tags: [NumPy, SciPy, Python, BLAS, CPU, Benchmarking]
content_type: How-to
domain: HPC application performance
application: NumPy and SciPy
app_family: scientific-computing
---

Python scientific computing can use native parallelism even when application code runs in one Python interpreter. NumPy and SciPy may load BLAS libraries with their own thread pools. Determine their effective configuration before comparing solver times or adding parallel Python workers. Otherwise, CPU oversubscription and inconsistent numerical-library builds can conceal the actual effect of a new processor architecture.

The [NumPy global configuration documentation](https://numpy.org/doc/stable/reference/global_state.html) discusses native linear-algebra threading. The [SciPy parallel execution notes](https://docs.scipy.org/doc/scipy/tutorial/parallel_execution.html) distinguish BLAS threading from explicit parallel options exposed by individual algorithms. This fixture has been executed using Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and threadpoolctl 3.6.0 on an isolated CPU authoring environment. It is a local correctness and runtime-control check.

## 1. Fix the input and the solver

A positive definite dense system has a dedicated solver path in SciPy. The test constructs such a matrix as a scaled identity plus a Gram matrix. Its right-hand side gives a known solution consisting of ones. Using `assume_a="pos"` requires the application to establish that its own matrix really has that structure. Keep matrix structure, precision, finite-value checking, library versions and CPU allocation identical in the comparison.

Save the following as `blas_solve.py`. The timer measures `solve`, including its finite check and internal work. Matrix construction, warm-up and output verification are outside the five repeated solve timings.

```python
import argparse
import statistics
import time
import numpy as np
import scipy
from scipy.linalg import solve
from threadpoolctl import threadpool_info, threadpool_limits

parser = argparse.ArgumentParser()
parser.add_argument('--n', type=int, default=768)
parser.add_argument('--threads', type=int, default=1)
args = parser.parse_args()
assert args.n > 0 and args.threads > 0
rng = np.random.default_rng(103)
g = rng.standard_normal((args.n, args.n))
with threadpool_limits(limits=1, user_api='blas'):
    a = np.array(g.T @ g + args.n * np.eye(args.n), order='F')
    b = a @ np.ones(args.n)
del g
print(f'numpy={np.__version__} scipy={scipy.__version__}')
with threadpool_limits(limits=args.threads, user_api='blas'):
    pools = [(p['internal_api'], p['num_threads'])
             for p in threadpool_info() if p['user_api'] == 'blas']
    print(f'BLAS pools={pools}')
    solve(a, b, assume_a='pos')
    elapsed = []
    for repeat in range(5):
        start = time.perf_counter()
        x = solve(a, b, assume_a='pos', check_finite=True)
        elapsed.append(time.perf_counter() - start)
    residual = np.linalg.norm(a @ x - b, ord=np.inf)
    scale = (np.linalg.norm(a, ord=np.inf) *
             np.linalg.norm(x, ord=np.inf) +
             np.linalg.norm(b, ord=np.inf))
    assert np.isfinite(x).all() and residual / scale < 1e-12
    assert np.max(np.abs(x - 1)) < 1e-10
print(f'n={args.n} threads={args.threads} residual_gate=PASS')
print(f'median_seconds={statistics.median(elapsed):.6f}')
```

The local small-case execution below establishes that both linked OpenBLAS pools reflect the selected limits and the known-answer gates pass. Timing the 128-element system on this environment is insufficient for a hardware performance conclusion.

```console
$ python blas_solve.py --n 128 --threads 1
numpy=2.3.5 scipy=1.17.0
BLAS pools=[('openblas', 1), ('openblas', 1)]
n=128 threads=1 residual_gate=PASS
median_seconds=0.000173
$ python blas_solve.py --n 128 --threads 2
numpy=2.3.5 scipy=1.17.0
BLAS pools=[('openblas', 2), ('openblas', 2)]
n=128 threads=2 residual_gate=PASS
median_seconds=0.000179
```

## 2. Choose a realistic problem size and CPU budget

Use a separate job allocation for the production-shaped test. Check the allowed Linux CPU list and physical core topology. The trial operates in one process, so test up to the reserved computation-core count. Threadpoolctl reports recognized native library settings and can change limits inside its context. The number actually participating in a particular short solve can be lower than that limit.

The fixture allocates multiple square double-precision arrays. One 4,096-by-4,096 array consumes 128 MiB before temporaries. Compute headroom for Gram construction, matrix addition and the solver's factorization workspace. Record aggregate job memory and avoid large allocations on login nodes.

Run matched repetitions at one, two, four and further eligible thread counts, keeping each within the allocation. For many independent solves, compare a process pool with a smaller native thread limit against a smaller number of processes with more native threads. Cap the product of active processes and per-process threads to the computation budget, reserving client overhead. Native-library thread limits are process-wide, so conflicting requests inside concurrent Python threads are unsafe as a resource-control mechanism.

## 3. Accept the complete workload

The backward-error expression scales the residual by the input, solution and right-hand-side norms. The separate known-solution check catches a different class of numerical regression. Real problems may be ill-conditioned, and small residuals do not necessarily imply small forward error. Use the scientific application's required criteria.

Choose the layout with the best accepted cases per allocated core-hour that fits memory and latency goals. Record CPU architecture, placement, BLAS library path and version, NUMA policy and raw timing samples. A process that performs best on a single socket may lose efficiency across sockets due to remote memory access. Preserve the baseline environment and restore the original thread limit if output validity or end-to-end job cost regresses.

## Primary references

- [SciPy, scipy.linalg.solve](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve.html)
- [NumPy, Global configuration options](https://numpy.org/doc/stable/reference/global_state.html)
- [threadpoolctl project documentation](https://github.com/joblib/threadpoolctl)

**Related acceptance guide:** [Rank-threshold decisions for least-squares workloads](/writing/numpy-lstsq-rank-physical-observable-acceptance/).

Related engineering method: [Certify rocBLAS strided-batch matrix layout before GPU GEMM comparisons](/writing/rocblas-strided-batch-layout-acceptance/).
