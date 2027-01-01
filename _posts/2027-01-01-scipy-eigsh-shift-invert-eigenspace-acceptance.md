---
layout: post
title: "SciPy eigsh: validate a shift-invert eigenvalue band and its complete eigenspace"
seo_title: "SciPy eigsh Shift-Invert: Sparse Eigenvalue and Eigenspace Acceptance"
description: "Qualify sparse interior eigenvalue extraction against residuals, multiplicity, orthogonality and a known eigenspace before benchmarking HPC modal solvers."
summary: "Check that a near-shift eigenvalue pair is complete and numerically valid, rather than selecting a configuration based only on convergence or matching printed frequencies."
date: "2027-01-01T17:40:10-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-eigsh-shift-invert-eigenspace-acceptance/
tags: [SciPy, Python, Sparse Eigenproblem, Modal Analysis, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A structural modal, diffusion or vibration analysis may need only the eigenmodes near an operating frequency rather than the whole spectrum. An interior eigenvalue extraction can appear successful while missing a repeated mode, returning a valid but irrelevant eigenpair, or consuming far more memory than its input sparse matrix suggests. These are distinct failure modes. Increasing the eigensolver iteration budget is not a universal remedy.

This acceptance method targets SciPy 1.17.0 and its [eigsh API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.eigsh.html). The procedure first validates the extraction against an analytically known two-dimensional real symmetric matrix; it then describes a separately proposed representative workload test. The small local regression below actually executed with Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. It is not a cluster performance benchmark or validation of a commercial finite-element solver.

## Define the spectral target before selecting a solver

For the standard symmetric eigenproblem, the operator A acts on a vector v such that Av = λv. The generalized modal problem may instead be Av = λMv, where M is a mass matrix; the residual and normalization must then include M. Treat these as different acceptance families. The fixture uses a standard real symmetric positive-definite discrete Laplacian. A directed graph or unsymmetrical linearization is not eligible merely because it is sparse.

An ordinary request for small algebraic eigenvalues addresses one end of the spectrum. With a nonzero shift σ selected near an interior band, SciPy's normal shift-invert mode targets transformed eigenvalues 1/(λ − σ). Asking for the largest transformed magnitudes then seeks eigenvalues closest to σ; it does not ask for the largest original eigenvalues. The API also supports an explicit inverse operator for the shifted solve. For sparse inputs and no supplied inverse, that solve can require an internal sparse factorization. A shift exactly on an eigenvalue makes the shifted operator singular in exact arithmetic; do not deliberately choose such a shift for a production workflow.

Specify in advance the physical interval and number of modes, any symmetry or sign conventions, the reference solution, and the acceptable error. A target expressed in angular frequency cannot automatically be used as an eigenvalue shift in a formulation where λ represents squared angular frequency. Record the conversion and units. If a mode cluster extends beyond the requested count k, performing a successful return with exactly k columns does not establish that every mode in the band was captured.

## Four separate numerical acceptance gates

| Gate | What it establishes | What it cannot establish alone |
|---|---|---|
| Eigenvalue error or interval membership | Target scalar values are plausible | Complete multiplicity |
| Original-operator residual | Each returned vector approximately satisfies its equation | Independent vectors |
| Orthogonality | Returned columns are independent under the selected metric | Correct target subspace |
| Subspace comparison and count | Closely spaced or degenerate band is recovered | Performance or physical model validity |

For a repeated eigenvalue, arbitrary orthonormal rotations within its invariant subspace are valid. Comparing the first returned vector element-by-element to a chosen analytic basis can reject a mathematically correct result. Compare the two orthonormal bases Q and V through the singular values of Q-transpose times V instead; in exact arithmetic identical subspaces have all singular values equal to one. The smallest value is especially useful when a supposed complete band actually contains dependent or wrong directions. Also evaluate the orthogonality and residual separately because this overlap calculation presumes orthonormal columns.

In the generalized case use the appropriate mass inner product and an accepted M-orthonormal basis. A Euclidean check on an unnormalized generalized basis would test the wrong condition. Thresholds must reflect precision, operator scale, physical tolerances and conditioning.

## Reproduce the known-answer sparse fixture

Create an isolated scratch directory. Save the following as `eigsh_band.py`; it allocates a sparse 64-by-64 real matrix and does not need any external mesh or production dataset. The two-dimensional grid uses the sum of two one-dimensional Dirichlet Laplacians. Discrete sine waves give independently computable eigenvalues and vectors; exchanging the two different coordinate wave numbers produces an exactly repeated eigenvalue. The target shift sits 0.05 above that value and is not coincident with it. The duplicate-column test intentionally corrupts the returned basis and must fail the subspace condition.


```python
import numpy as np, scipy
from scipy.sparse import diags, eye, kron
from scipy.sparse.linalg import eigsh

n=8
T=diags([-np.ones(n-1),2*np.ones(n),-np.ones(n-1)],[-1,0,1],format="csc")
A=(kron(eye(n,format="csc"),T)+kron(T,eye(n,format="csc"))).tocsc()
grid=np.arange(1,n+1)
basis=np.sqrt(2/(n+1))*np.sin(np.pi*np.outer(grid,grid)/(n+1))
one=2-2*np.cos(np.pi*grid/(n+1))
exact=float(one[0]+one[1])
Q=np.column_stack([np.kron(basis[:,0],basis[:,1]),np.kron(basis[:,1],basis[:,0])])
sigma=exact+0.05
w,V=eigsh(A,k=2,sigma=sigma,which="LM",ncv=20,tol=1e-12,
          v0=np.random.default_rng(52).normal(size=n*n))
R=A@V-V*w
r=np.linalg.norm(R,axis=0).max()
orth=np.linalg.norm(V.T@V-np.eye(2),ord=2)
sv=np.linalg.svd(Q.T@V,compute_uv=False)
gap=np.max(np.abs(w-exact))
print(f"NumPy {np.__version__} | SciPy {scipy.__version__}")
print(f"n={A.shape[0]}, nnz={A.nnz}, sigma={sigma:.9f}")
print(f"target eigenvalue={exact:.9f}; computed={w[0]:.9f}, {w[1]:.9f}")
print(f"max eigenvalue error={gap:.3e}; max residual norm={r:.3e}")
print(f"orthogonality defect={orth:.3e}; minimum overlap singular value={sv.min():.12f}")
assert gap < 1e-10 and r < 1e-9 and orth < 1e-10 and sv.min() > 1-1e-10
bad=V[:,[0,0]]
badsv=np.linalg.svd(Q.T@bad,compute_uv=False)
print(f"duplicate eigenvector minimum overlap={badsv.min():.3e}")
assert badsv.min() < 1e-10
print("PASS: target multiplicity, residual, orthogonality and subspace; duplicate rejected")
```

The command and result below are from the local fixture. Thread settings constrain common CPU math-library pools; they do not by themselves set CPU affinity.

```text
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python eigsh_band.py
NumPy 2.3.5 | SciPy 1.17.0
n=64, nnz=288, sigma=0.638525872
target eigenvalue=0.588525872; computed=0.588525872, 0.588525872
max eigenvalue error=1.110e-16; max residual norm=2.014e-15
orthogonality defect=2.237e-16; minimum overlap singular value=1.000000000000
duplicate eigenvector minimum overlap=1.177e-17
PASS: target multiplicity, residual, orthogonality and subspace; duplicate rejected
```

The residual is evaluated against A itself rather than the inverse operator, and the independently derived exact pair is recovered. The duplicated vector still belongs to the target eigenspace individually; the overlap gate catches the missing direction. The specific floating-point values can change with numerical libraries and hardware. Keep the declared tolerances rather than requiring byte-identical printed residuals. The small residual thresholds apply to this dimensionless unit-scale model only.

## Qualify a representative matrix and node allocation

After the fixture passes, use a versioned, authorized representative matrix exported in the same formulation as the scientific workload. Preserve the row/column mapping, boundary conditions, sparsity, units, dtype and, if applicable, the mass matrix. Verify symmetry within a predeclared tolerance and ensure the matrix is not an unrelated preconditioned operator. Hash the exact input, not just the assembled dimensions. Run the known-answer check again after changing any solver, BLAS, precision or node-image version.

For a low-end reference band compare the unshifted smallest-algebraic extraction with the shifted method where scientifically appropriate. For the interior case obtain an independent trusted solution on a reduced problem and record its band counts and subspace basis. For a full-scale case record a defensible method of establishing completeness, including interpretation of gap estimates or a verified eigenvalue count; individual residuals alone cannot prove completeness. Increase k or move the shift if a requested band boundary cuts through a repeated cluster. Review `ncv`, the Krylov subspace size, explicitly; the documented choice must exceed k and increasing it can raise memory cost, while a too-small search space can impede convergence. Vary one parameter at a time, and do not silently publish partial converged eigenvectors if a solver exception is raised.

Capture sparse operator storage, shifted-factor storage if accessible, process or job peak memory, factorization time separately from repeated extraction time, iteration counts when exposed, and residual/subspace audits at every point. A matrix with N unknowns and k output vectors also carries at least the dense output-vector footprint; increasing search space adds further workspace. Do not use N and input nonzeros alone to estimate the shifted factor's fill. The [SciPy SuperLU ordering and fill acceptance guide](/writing/scipy-superlu-column-ordering-fill-acceptance/) outlines a separate method to investigate factorization storage. A Python `eigsh` call on one process is not a distributed sparse eigensolver; launching independent identical processes with MPI will not distribute one matrix. Select a genuinely distributed implementation, with separately qualified interfaces, when the required sparse factors or vectors do not fit a node.

## Decision and rollback

Approve a candidate only when the original-operator residual, normalization, modal count and target-band comparison pass together on the representative acceptance suite and the measured resource envelope remains below the owner's node limits with agreed margin. A fast result with an omitted repeated mode is a failed run, not a lower-cost solution. Label any result with no independent completeness check explicitly.

Keep prior verified solver parameters and immutable matrices. If changing the shift or search dimension causes nonconvergence, a wrong physical interval or memory exhaustion, stop the isolated candidate and restore the prior configuration. Avoid increasing limits or running additional concurrent jobs on production resources as a diagnostic. Compare against the [Ansys Mechanical modal Lanczos validation guide](/writing/ansys-mechanical-modal-lanczos-solver-validation/) for domain-level modal decisions and [PETSc KSP convergence and preconditioner scaling](/writing/petsc-ksp-preconditioner-convergence-scaling/) for residual and resource accounting in the related linear-solver stage.

## Primary reference

- [SciPy 1.17.0: eigsh](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.eigsh.html) — operator forms, mode, shift, transformed selection, search dimension and convergence behavior. Accessed January 1, 2027.
