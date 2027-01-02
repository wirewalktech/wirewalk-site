---
layout: "post"
title: "cuSOLVER batched Cholesky: accept matrices, not just a successful call"
seo_title: "cuSOLVER batched Cholesky: per-matrix factorization and solve validation"
description: "Qualify cuSOLVER batched positive-definite factorization with per-matrix status, triangular storage, residual checks and accepted-work accounting."
summary: "A CPU fixture and target GPU test plan expose the difference between successful batch submission, numerical factorization, and physically useful solves."
date: "2027-01-02T06:38:36-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cusolver-batched-cholesky-matrix-admission/"
tags: ["CUDA", "cuSOLVER", "Dense Linear Algebra", "Scientific Computing"]
content_type: "Technical guide"
domain: "Accelerated library numerical admission"
reference_topics: ["accelerators", "benchmarking", "parallel-programming", "architecture-procurement"]
---

Many ensemble, inverse-problem, covariance and local implicit-solver workflows accumulate a queue of small symmetric systems and factor them together. A GPU is a natural place to process a homogeneous group of matrix sizes. But the result of an accelerated batched library call and the validity of the individual systems are different facts. Some members of the offered batch may not satisfy the chosen Cholesky method's positive-definite assumption. The workload can proceed quickly while generating invalid results, or it can reject an entire batch and squander the work already completed successfully.

Architects should ask for accepted system solutions per unit of wall time and accelerator time, together with a numerical failure ledger, rather than only factorizations per second. The test in this guide is specific to the legacy typed dense batched API in [cuSOLVER 12.8, distributed with CUDA Toolkit 12.8.1](https://docs.nvidia.com/cuda/archive/12.8.1/cusolver/index.html), especially sections 2.4.2.19 and 2.4.2.20. It does not apply every workspace or output convention of that API to the generic, unbatched or distributed solver interfaces.

## Three admission boundaries

With `cusolverDnDpotrfBatched`, the device-resident pointer array identifies the individual double-precision matrices. Each points to column-major storage with an adequate leading dimension. For `CUBLAS_FILL_MODE_LOWER`, the lower triangle is the input representation and receives the factor; for upper the corresponding triangle is used. That is an in-place transformation of the matrix buffers. The Cholesky algorithm requires a Hermitian positive-definite matrix, symmetric in the real-valued case. Use a general linear solver rather than passing arbitrary matrices to Cholesky when the problem does not have that property.

According to the pinned cuSOLVER documentation, an API-wide invalid parameter is different from a numerical failure in the batch: on successful factorization API status, inspect the device output array's entry for each matrix. Zero indicates a completed factorization of that matrix; a positive entry identifies the first leading submatrix failing positive definiteness. Under the documented invalid-value status, entry zero can carry a negative invalid-parameter index. A host library status does not establish that all matrices in a successful batch are valid, and the device array must be read only after completion. Treat non-success CUDA synchronization or copying as a separate failure from these mathematical statuses.

The batched solve `cusolverDnDpotrsBatched` takes a previously factored matrix and a device pointer array of right-hand sides. The pinned API supports one right-hand side per system for this batched routine. Its device `info` argument is a scalar concerned with invalid input, not a replacement for the per-matrix result of factorization. The right-hand side storage becomes solution storage. The unused matrix triangle may be used for scratch, so do not rely on it surviving the solve. Preserve an original canonical matrix and right-hand side in a separate immutable reference when testing.

| Boundary | Required evidence |
|---|---|
| Library admission | Driver/toolkit, device, shape, type, triangle, pointer-array identity, leading dimensions, checked API status |
| Matrix admissibility | Completed factorization for that matrix ID, zero result code, finite factor and factor reconstruction residual |
| Solution acceptance | Completed solve of a valid factor, finite solution, original-system residual, domain-specific output checks |

A valid matrix is a property of the represented data, not just the declared matrix type or covariance label. Ill-conditioned positive-definite matrices can factor and still be problematic for the downstream scientific use. Check symmetry and units at the data producer; if only one triangle is provided, explicitly reconstruct the represented symmetric matrix rather than compare against an unused or poisoned triangle.

## Local known-answer exercise

The following small standard-library Python control calculates the lower Cholesky factor and checks the relative infinity-norm reconstruction error for positive-definite examples. It aborts a factorization at a nonpositive or nonfinite diagonal pivot. This handcrafted CPU control is not cuSOLVER and its arithmetic is not a general predictor of GPU floating-point behavior. The matrices have small exactly representable entries, chosen to test a clear validity distinction rather than a numerical sensitivity claim.

Save the following as `chol_gate.py` and run it from a disposable local directory.

```python
from math import sqrt, isfinite, fsum

# Small real-symmetric matrices; not a library emulator.
def factor(a):
    n = len(a)
    l = [[0.0] * n for _ in a]
    for i in range(n):
        for j in range(i + 1):
            v = a[i][j] - fsum(l[i][k] * l[j][k] for k in range(j))
            if i == j:
                if not isfinite(v) or v <= 0:
                    return i + 1, None
                l[i][j] = sqrt(v)
            else:
                l[i][j] = v / l[j][j]
    return 0, l

def rel_error(a, l):
    n = len(a)
    r = max(fsum(abs(a[i][j] - fsum(l[i][k] * l[j][k]
                                    for k in range(n)))
                 for j in range(n)) for i in range(n))
    scale = max(fsum(abs(x) for x in row) for row in a)
    return r / scale

items = [
    ("well", [[4., 2.], [2., 5.]]),
    ("indef", [[1., 2.], [2., 1.]]),
    ("singular", [[1., 1.], [1., 1.]]),
    ("other", [[9., 0.], [0., 16.]]),
]
accepted = []
for name, a in items:
    info, l = factor(a)
    residual = rel_error(a, l) if l is not None else None
    allow = info == 0 and residual is not None and residual < 1e-12
    print(name, 'pivot=', info, 'rel_residual=',
          f'{residual:.3e}' if residual is not None else 'not-computed',
          'ACCEPT' if allow else 'HOLD')
    if allow:
        accepted.append(name)
assert accepted == ['well', 'other']
print('accepted', accepted, 'of', len(items), 'offered matrices')
```

```console
$ python chol_gate.py
well pivot= 0 rel_residual= 0.000e+00 ACCEPT
indef pivot= 2 rel_residual= not-computed HOLD
singular pivot= 2 rel_residual= not-computed HOLD
other pivot= 0 rel_residual= 0.000e+00 ACCEPT
accepted ['well', 'other'] of 4 offered matrices
```

The indefinite matrix has a positive first leading minor but fails the second; the singular positive-semidefinite matrix does likewise. Merely testing the first pivot or trusting a batch-wide status misses both. The valid matrices have exact small factors. No attempt is made to solve using an incomplete factor. A deliberately small relative factor residual threshold of `1e-12` belongs only to this double-precision toy. For large ill-conditioned inputs, tolerances should reflect precision, scaling, dimension and the application's sensitivity. Positive definiteness and a small residual answer different questions: a residual is evidence of the computed factor's relation to the original matrix, while numerical conditioning affects the reliability of a derived solution.

## Target GPU harness: stage and observe

Reserve a nonproduction test allocation with explicit GPU access, a known CUDA 12.8.1 build and compatible driver, adequate host reference memory and a short site-approved wall-clock limit. Use the site's ordinary compiler/module mechanism. Collect read-only version and device inventory with `nvcc --version`, `nvidia-smi -L`, `nvidia-smi`, and inside the harness the runtime, driver, and library build identifiers. Do not set persistence mode, application clocks or device resets to make the test pass. Build a separate binary in scratch; the target harness described below was not executed in the local CPU runner.

Start with the four exact matrices above and a single `n=2`, `lda=2`, `ldb=2` shape. Build host reference arrays in column-major order, allocating each device matrix and a separately sized device pointer table. Allocate `batchSize * sizeof(int)` for the factorization information and a separate scalar for solve information. Initialize outputs to a sentinel before each isolated trial; keep submissions and copies in a single explicit stream with `cusolverDnSetStream` on the handle. In native C++ a double-precision test can use these calls, with all statuses checked:

```cpp
// d_Aarray and d_Barray are device arrays of device pointers.
// d_factor_info has batchSize entries; d_solve_info is one int.
auto status = cusolverDnDpotrfBatched(
    handle, CUBLAS_FILL_MODE_LOWER, n, d_Aarray, lda,
    d_factor_info, batchSize);
// Check status; synchronize the bound stream and copy d_factor_info.
// Form a separate compact device pointer array d_good_A/d_good_B
// of zero-info factors with validated reconstructions only.
// Skip this call if good_count is zero.
auto solve_status = cusolverDnDpotrsBatched(
    handle, CUBLAS_FILL_MODE_LOWER, n, 1, d_good_A, lda,
    d_good_B, ldb, d_solve_info, good_count);
// Check solve_status, synchronize, copy info and each solution.
```

The snippet is an API sequence, not a complete executable. Include `cusolverDn.h` and `cuda_runtime.h` in the harness; a locally owned source can be built with `nvcc -O2 chol_batch.cu -lcusolver -o chol_batch`. If the environment requires a CUDA architecture option, select a toolkit-supported target matching the allocated device, and record the final compilation flags. Do not mix runtime libraries from a different module than the headers. Keep all pointer tables, matrix buffers, stream and handle alive until the operation and copies finish. If a factorization reports an asynchronous error, stop rather than compact a partial or indeterminate array.

The compaction stage is part of real workload cost and correctness. Bind an immutable matrix ID to each initial pointer-table slot, then retain that ID when remapping good entries to dense solve slots. Compare only with the original reference corresponding to the remapped ID. Preserve failed input and reason for a supported fallback or quarantine. Do not solve an invalid factor just to make the acceptance test finish. If API status or a preceding device error makes even the factorization array invalid, hold the entire batch.

## Check the result and the denominator

For each known-answer valid matrix choose a known vector such as `x_ref = (1, -2)`, compute its reference right-hand side `b = A x_ref` before accelerator factorization, and compare the completed solution to `x_ref`. Compute

```text
r = ||A x - b||_inf
scale = ||A||_inf ||x||_inf + ||b||_inf
relative_backward_error = r / scale
```

Handle zero scale explicitly: require zero residual and the domain's appropriate convention, rather than silently dividing by zero. Reject nonfinite results. Compare reconstruction of the used triangle to the original symmetric representation before any solve uses the opposite triangle as workspace. A small backward error and a small forward error on a known well-conditioned system are complementary checks. Near-singular cases can pass a reconstruction threshold yet differ materially in inferred quantities, and deserve their own validation criteria.

Repeat the GPU experiment with padded leading dimensions and with the upper triangle path in separate allocations. Use a bounded set of nonaddressed padding sentinels to catch pointer-stride or copy-count mistakes in your own harness; do not place sentinel assumptions in the unused triangle of a solver documented to write it. Reorder matrix IDs to ensure the per-matrix information follows data, not an assumed slot order. Test the all-valid batch, mixed batch, all-invalid batch with zero solve submissions, and a safely prevalidated host-side bad-shape rejection case. Avoid deliberately out-of-bounds native calls. Every accepted solve should also have the expected application representation and data-generation identity.

For a capacity report maintain counts of offered matrices, authorized fallbacks, factorization successes, completed solves, accepted solves and pending/quarantined matrices. Include packing, transfers, factorization, collection of per-matrix information, compaction, solve, result retrieval and correctness checks in the service interval that actually matters. A high throughput based only on valid matrices after discarding failures is not the offered workload's delivery rate. Compare CPU and GPU with the same problem cohort and method semantics, and distinguish warm persistent buffers from cold setup.

Do not replace a mathematical failure by adding a diagonal shift unless the application owner has established what the shifted problem means, with appropriate tolerances and validation. A prior correct serialized solver is a useful rollback path until the batched implementation returns the same accepted outputs under the relevant matrix distribution. For adjacent matrix-product and workload evidence, see [cuBLASLt alignment and workspace qualification](/writing/cublaslt-algorithm-alignment-workspace-qualification/) and [buy validated solver capacity, not GPU memory](/writing/buy-validated-solver-capacity-not-gpu-memory/).
