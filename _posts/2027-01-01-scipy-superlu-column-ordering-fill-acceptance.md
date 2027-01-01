---
layout: post
title: "SciPy SuperLU: qualify column ordering and sparse-factor fill"
seo_title: "SciPy Sparse LU: SuperLU Ordering, Fill and Solver Acceptance"
description: "Compare SuperLU column orderings on a fixed sparse system, measure actual factor entries and validate repeated right-hand-side solutions before sizing HPC memory."
summary: "Separate structural fill, factorization memory, solve cost and numerical accuracy when selecting a sparse direct-solver ordering."
date: '2027-01-01T09:24:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-superlu-column-ordering-fill-acceptance/
tags: [SciPy, Python, Sparse Solver, SuperLU, Memory]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
---

A sparse thermal, electrostatic or structural system can fit comfortably into memory before factorization and then exceed a node's memory limit after elimination creates new nonzero entries. Increasing the number of solver jobs per node based on the input matrix's nonzero count alone is particularly risky. The practical comparison is not only faster factorization: it is how much factor storage is created, whether the solutions satisfy the same equations, and whether the resources available to the job can support the complete solve.

This procedure targets SciPy 1.17.0. The [`splu` documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.splu.html) describes its compressed sparse column (CSC) input conversion and the supported column-ordering choices, including COLAMD and minimum-degree ordering on the structure of the matrix plus its transpose. The [SuperLU object documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.SuperLU.html) identifies the factors, permutations and solve method. The small fixture below ran locally on Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0 to check fill and correctness; no production matrix timing or cluster capacity was measured.

## Fix the numerical system first

Keep the physical mesh, boundary conditions, constraints, equation ordering at input, coefficient dtype and right-hand sides identical. Record the sparse format, shape, number of stored nonzeros after summing duplicates and dropping explicit zeros, and matrix fingerprint. Do not compare a matrix where boundary rows have been removed to one where they remain. If production uses constrained degrees of freedom or nonsymmetric terms, the toy system below cannot represent the pivoting and fill behavior of that real problem.

Choose two manufactured solutions, construct their right-hand sides by applying the matrix, and compare every candidate with those known solutions. The test uses a 24-by-24 grid and a finite-difference Laplacian with fixed homogeneous boundary treatment. It compares ordering only; default pivoting and other factorization settings remain unchanged.

## Reproduce the fill and residual gates

Save as `sparse_lu_gate.py`. Factor once per ordering and solve two right-hand sides together. The reported entry count includes the stored unit diagonal of the lower factor; it is a consistent count, not an allocation-size estimate.

```python
import numpy as np
import scipy
from scipy.sparse import diags, eye, kron
from scipy.sparse.linalg import splu

n=24
t=diags([-np.ones(n-1), 2*np.ones(n), -np.ones(n-1)], [-1,0,1])
a=(kron(eye(n),t)+kron(t,eye(n))).tocsc()
a.sum_duplicates()
a.eliminate_zeros()
i=np.arange(n*n, dtype=np.float64)
x_ref=np.column_stack((np.sin(i/53), np.cos(i/41)))
b=a@x_ref
print(f"SciPy {scipy.__version__}; matrix={a.shape}; nnz={a.nnz}; rhs={b.shape[1]}")
for order in ("NATURAL", "COLAMD", "MMD_AT_PLUS_A"):
    lu=splu(a, permc_spec=order)
    x=lu.solve(b)
    resid=np.linalg.norm(a@x-b,axis=0)/np.linalg.norm(b,axis=0)
    error=np.linalg.norm(x-x_ref,axis=0)/np.linalg.norm(x_ref,axis=0)
    assert np.isfinite(x).all()
    assert np.max(resid)<1e-12 and np.max(error)<1e-11
    print(f"{order}: factor entries={lu.L.nnz+lu.U.nnz}; residual and solution gates: PASS")
```

The following commands and results are from an isolated local CPU run:

```console
$ export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
$ python sparse_lu_gate.py
SciPy 1.17.0; matrix=(576, 576); nnz=2784; rhs=2
NATURAL: factor entries=27694; residual and solution gates: PASS
COLAMD: factor entries=17416; residual and solution gates: PASS
MMD_AT_PLUS_A: factor entries=11448; residual and solution gates: PASS
```

In this particular matrix the minimum-degree candidate produced fewer stored factor entries than the other two. The count includes indices and coefficients only indirectly: sparse-factor object buffers also contain index arrays and offsets, while the peak during factorization can include temporary workspaces, input copies and allocator overhead. The result therefore cannot be converted into a GB-per-node procurement estimate without measuring real matrices. It also does not establish which ordering is fastest. A nonsymmetric or ill-conditioned problem can prefer a different ordering and may require a separate numerical-stability review.

## Qualify a realistic allocation

1. Use an exclusive test node or isolated job allocation with an explicit memory limit and enough headroom for one factorization. Keep its CPU and NUMA placement constant while comparing orderings. Do not attempt larger matrices than your memory safety budget.
2. For one candidate per fresh process, time format conversion, factorization, first solve, repeated solves and any application post-processing separately. Record process peak resident memory (for example, a local Linux `/usr/bin/time -v` wrapper), cgroup memory limit and peak when available, factor entries and total wall time. Record whether factors remain resident across solves.
3. For production multiple-load cases, reuse the factor only when the coefficient matrix is unchanged. A change in material state, fluid coefficients or nonlinear tangent matrix requires the application to establish whether previous factors remain valid.
4. Include the equation residual, solution error for known cases, and domain-specific observables such as energy balance or a calibrated sensor response. Normalize residuals per right-hand side, rather than allowing one large RHS to hide a bad smaller one.
5. Compare weak and strong problem families separately: larger systems may fill at different rates. A small successful factorization does not establish scaling for a production mesh.

## Decision and rollback

Choose an ordering only when every numerical gate passes and the realistic matrix family's peak memory and time-to-solution improve or fit the allocation budget. Set jobs-per-node from peak memory and measured concurrent contention, not the factor entry count alone. Keep the prior ordering and factorization settings for rollback. If no direct factor meets the budget, evaluate an iterative method with a preconditioner and independently check its convergence criteria; that is a different solver comparison.

Read the [PETSc KSP preconditioner validation](/writing/petsc-ksp-preconditioner-convergence-scaling/) for distributed iterative solvers, the [Ansys sparse solver memory guide](/writing/ansys-mechanical-sparse-solver-memory/) for a commercial engineering workflow, and [NUMA first-touch validation](/writing/test-hpc-solver-numa-first-touch-memory-placement/) for placement-sensitive allocations. None of those performance envelopes can be inferred from the 576-row fixture.
