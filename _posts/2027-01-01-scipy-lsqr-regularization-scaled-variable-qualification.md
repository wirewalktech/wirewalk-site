---
layout: post
title: 'SciPy LSQR: preserve the physical regularization objective under column scaling'
seo_title: 'SciPy LSQR Scaling: Damping, Adjoint and Physical Residual Tests'
description: Qualify sparse least-squares scaling, transformed damping and physical-coordinate residuals against an independent augmented-system reference.
summary: A native LSQR fixture tests a correct augmented operator and catches a converged solution that regularizes in the wrong coordinates.
date: "2027-01-01T22:36:16-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-lsqr-regularization-scaled-variable-qualification/
tags:
- SciPy
- Sparse Least Squares
- Inverse Problems
- Regularization
- Benchmarking
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Large scientific inverse problems often produce a rectangular least-squares system. A tomography reconstruction, regression against a finite-element basis, or instrument calibration may require solving from a sparse design matrix or a matrix-free forward and adjoint model. The number of unknowns can be large enough to rule out forming a dense normal-equations matrix. LSQR is a useful iterative method, but a change to column scaling, row weighting, or damping may change the physical minimization objective. A converged solver flag and a lower iteration count do not prove the solution represents the same inferred physical parameters.

SciPy 1.17.0's [LSQR reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.lsqr.html) specifies undamped and damped least-squares objectives, residual estimates, stopping tolerances and support for sparse and linear operators. The [LinearOperator API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.LinearOperator.html) describes matvec and adjoint behavior. The local test below executed with SciPy 1.17.0 and NumPy 2.3.5; it solves a four-observation, two-parameter synthetic problem, not a real inversion or distributed performance test.

## State the objective in physical coordinates

For a real matrix A, observations b, unknown vector x, prior or reference x0, and regularization coefficient alpha, the damped objective in this guide is

F(x) = ||A x - b||² + alpha² ||x - x0||².

The second term is deliberately specified in the declared coordinates and units of x. If heterogeneous parameter units require a nondimensionalization or a different prior covariance, define that regularization explicitly as part of the physical problem. The native scalar damping in LSQR uses a scalar multiple of identity in the variable coordinates actually given to the solver. This is not generally equivalent to an arbitrary physical prior covariance. Some scientific problems require a different regularization operator L: the augmented system is then [A; L], with the appropriate prior target. A weighted data misfit similarly changes A and b together according to the declared data-error model.

Now choose a positive diagonal column scale S to improve the balance of the columns, and solve in a new variable z with x = S z. The transformed physical objective is

F(S z) = ||A S z - b||² + alpha² ||S z - x0||².

Calling LSQR on A S with the same scalar damp and a transformed prior in z minimizes ||A S z - b||² + alpha² ||z - S^(-1) x0||² instead. The regularizer has changed. Unless the chosen transformation preserves the intended penalty (or a compensating transformed operator is supplied), this candidate solves another inverse problem. A small reported residual in z-space therefore cannot establish scientific correctness.

An explicit augmented operator corrects the issue: construct B = [A S; alpha S], c = [b; alpha x0], and ask for an *undamped* LSQR solution to min ||B z - c||². The desired result is S z. For a matrix-free implementation the forward product concatenates A(S z) with alpha(S z); the transpose product for real variables is S^T(A^T v_data + alpha v_prior). For complex-valued physics generalize to the appropriate Hermitian adjoint. Preserve units, scaling direction, prior and observation order. In a multi-rank solver or wrapper, validate rank ownership of both vectors and the collective inner products; the SciPy API is not itself a distributed least-squares engine.

## Run a native fixture and a different-objective negative control

Use the following synthetic data. The second design column is deliberately much larger than the first, and the nonzero reference parameter makes it impossible to assume zero prior. A dense least-squares solve of the augmented *physical* matrix is an independent small reference. Compare native physical-coordinate LSQR, operator-scaled LSQR with transformed regularizer, and a candidate that incorrectly passes the scalar damping in z coordinates. The test checks stationarity of the original objective (half the gradient), the damped norm from LSQR and a forward/adjoint dot-product identity. It avoids forming a normal system to solve the reference. Save as `scipy_lsqr_scaled.py` in an approved scratch directory.

```python
import numpy as np, scipy
from scipy.sparse import csr_array
from scipy.sparse.linalg import lsqr, LinearOperator

A=np.array([[1.,20.],[0.,10.],[1.,-10.],[2.,5.]])
b=np.array([4.,2.,-1.,3.])
prior=np.array([.2,-.1])
alpha=2.
S=np.diag(1/np.linalg.norm(A,axis=0))
rhs=np.r_[b,alpha*prior]
B=np.vstack([A,alpha*np.eye(2)])
xr=np.linalg.lstsq(B,rhs,rcond=None)[0]
p=lsqr(csr_array(A),b,damp=alpha,x0=prior,atol=1e-13,btol=1e-13)
op=LinearOperator((6,2),dtype=float,
    matvec=lambda z: np.r_[A@(S@z),alpha*(S@z)],
    rmatvec=lambda v:S.T@(A.T@v[:4]+alpha*v[4:]))
z=lsqr(op,rhs,atol=1e-13,btol=1e-13)
wrong= S@lsqr(csr_array(A@S),b,damp=alpha,
              x0=np.linalg.solve(S,prior),atol=1e-13,btol=1e-13)[0]
x=S@z[0]
objective=lambda y: np.linalg.norm(A@y-b)**2+alpha**2*np.linalg.norm(y-prior)**2
stationary=lambda y: np.linalg.norm(A.T@(A@y-b)+alpha**2*(y-prior))
r=np.arange(6,dtype=float)-2
q=np.array([.4,-.3])
adj=np.abs(np.dot(op@q,r)-np.dot(q,op.rmatvec(r)))
print(f"SciPy {scipy.__version__}; NumPy {np.__version__}")
print(f"reference={xr.round(6).tolist()}; native={p[0].round(6).tolist()}; restored={x.round(6).tolist()}")
print(f"wrong={wrong.round(6).tolist()}; objectives={objective(x):.6f}/{objective(wrong):.6f}")
print(f"stationary={stationary(x):.3e}; wrong={stationary(wrong):.3e}; adjoint error={adj:.3e}")
print(f"stop={p[1]}/{z[1]}; itn={p[2]}/{z[2]}; damped residual={p[4]:.6f}")
assert np.allclose(p[0],xr,rtol=0,atol=1e-12)
assert np.allclose(x,xr,rtol=0,atol=1e-12)
assert abs(p[4]**2-objective(x))<1e-10
assert stationary(x)<1e-10 and adj<1e-12
assert objective(wrong)>objective(x)+.1 and stationary(wrong)>1.
```

Actual local execution January 1, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 python scipy_lsqr_scaled.py
SciPy 1.17.0; NumPy 2.3.5
reference=[0.623463, 0.178268]; native=[0.623463, 0.178268]; restored=[0.623463, 0.178268]
wrong=[0.488752, -0.043128]; objectives=1.877834/34.083547
stationary=1.460e-14; wrong=1.421e+02; adjoint error=0.000e+00
stop=2/2; itn=2/2; damped residual=1.370341
```

The native and restored solutions agree with the independent physical-coordinate reference, and their objective is lower than the wrong scaled solution under the intended criterion. The wrong solution can still be the correct solution of its *own* mathematical problem; that does not make the corresponding inversion acceptable. In the fixture, both correct solvers return stop code 2, indicating a least-squares result rather than exact equality of A x and b. The two iterations arise from this tiny construction, not a claim about convergence rate on a scientific dataset.

The original data-residual norm and the damped/augmented residual are distinct fields in LSQR's return tuple. A residual against [A; L] combines observation discrepancy and prior penalty in the weighted objective. Hold both terms separately in the acceptance record; comparing only the combined total could hide an unapproved tradeoff. Independently evaluate stationarity, the physical observation misfit, prior departure and scientifically relevant prediction/error quantities. Report both the return codes and the actual residual checks. Estimated conditioning and rank behavior are useful diagnostics, but do not replace a demonstrated acceptable reconstruction.

## Establish a stageable inverse-problem accuracy contract

Start with a frozen subset of a permitted synthetic or staging dataset. Record physical column identities, row and parameter units, observation weights, prior coordinates, regularizer, scaling matrix, input checksums, sparse storage representation, numerical dtype and expected sensor or simulation noise. If data weighting is changed, explicitly revise the scientific objective. A row scaling of an inconsistent unweighted least-squares system generally changes which observations are favored, even where column rescaling can be made equivalent by changing variables. A row-weighting experiment must compare the intended weighted objective and uncertainty policy, not just residual magnitudes between different objectives.

Build a controlled small case with full direct SVD or dense least squares for the exact augmented problem. Include nearly dependent columns and meaningful prior/reference deviations so the test exercises conditioning as well as column mapping. Validate matrix-free forward and adjoint products against an assembled small matrix for several deterministic vectors with components at physical domain boundaries. Use asymmetric rectangular inputs; a symmetric matrix could conceal an erroneous transpose. For rank-spanning adapters, check ownership, any required halo exchange, self-adjoint assumptions, and global residual assembly under several decompositions. Run with and without a valid reversible scale, and include an intentionally wrong regularizer as a failure test.

For the scientific problem, establish tolerances before running candidates. Use absolute error on observables close to zero, relative error elsewhere, relevant physical constraints, noise floor and uncertainty policy. The fixture's tolerance is appropriate for its tiny float64 arithmetic, not a universal acceptance specification. The LSQR stopping tolerances are about estimated backward error; high condition number can make the physical parameter error much larger than the residual error. Tightening tolerances far beyond input accuracy is not evidence that physical uncertainty improved. Reserve a separate validation set or forward prediction under known conditions to check inversion adequacy. If the underlying inverse problem is nonidentifiable, distinguish a family of acceptable predictions from an inferred unique parameter set. Damping is a modeling choice, not a method for proving identifiability.

Run a bounded sweep with explicit iteration limits and reviewed stopping policies. Record distinct failures such as a reached iteration budget, nonfinite intermediate values, unacceptable conditioning estimate, incorrectly mapped parameters, or failure to meet the external validation threshold. Reject candidates that only stop faster by relaxing their objective or tolerances. If using warm starts, preserve whether x0 is the regularization prior, initial guess, or both under the chosen interface; changing x0 in a damped formulation changes the objective. An undamped correction method and a prior-conditioned inverse problem are not interchangeable.

## Budget matrix representation and verified work

A real rectangular dense A of m by n values in float64 requires 8mn bytes of matrix payload. For m=1,000,000 and n=100,000, this is 800 GB in decimal units before workspace. A CSR representation requires values, column indices and row offsets, with actual index widths and nonzero counts examined separately. A matrix-free formulation may avoid those allocations but still requires forward/adjoint state, output, communications for distributed adapters and iterative work vectors. The augmented operator adds n rows in the scalar-damping case, but the regularizer can be applied without materializing a dense identity. These are capacity considerations, not observed memory measurements.

LSQR iteration time combines repeated forward and adjoint applications and vector reductions. Record setup (scale calculation, conversion and preconditioner when applicable), product counts, reduction synchronization, solve wall time, actual high-water memory and output/write time. The transpose may have a radically different communication or memory-access pattern from the forward pass on irregular geometries; monitor both. Comparing iteration counts without accounting for setup and each product's cost can mislead. Time complete runs under identical objective, output tolerance, resource allocation, local thread placement and input revision. Compare valid solved cases per unit of committed node time, not faster incorrect cases. No local controlled test of the objective above establishes a GPU, distributed fabric or large-memory system advantage.

Promote a scaling or solver change only after restored physical parameters, data/external checks, prior penalty, stationarity and termination evidence agree with the approved objective. Preserve the immutable pre-change configuration and prior; return to it for any failed validation or unexpectedly changed stop behavior. Document the failure as an objective mismatch or numerical failure rather than merely calling it a convergence problem. Revisit the science model when proposing a different regularization, and do not adjust damping solely to improve a procurement benchmark.

## Related engineering guides

- [NumPy least-squares rank and physical observable checks](/writing/numpy-lstsq-rank-physical-observable-acceptance/) addresses independent numerical observables and rank.
- [PETSc preconditioner convergence and scaling](/writing/petsc-ksp-preconditioner-convergence-scaling/) covers the performance boundary of iterative solver setup.
- [SciPy sparse matrix exponential actions](/writing/scipy-matrix-exponential-action-conservation/) illustrates independent operator and adjoint validation for a different operation.
- [HPC Applications](/applications/) and the [Reference Library](/library/) support related numerical engineering methods.
