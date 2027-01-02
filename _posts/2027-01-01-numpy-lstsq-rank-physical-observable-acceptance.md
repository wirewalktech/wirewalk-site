---
layout: post
title: "NumPy least squares: qualify effective rank against physical observables"
seo_title: "NumPy lstsq: Rank Cutoff, Residual and Calibration Acceptance Testing"
description: "Test singular-value rank cutoff, explicit residuals and held-out observable error before changing linear calibration solvers, precision or HPC math-library configuration."
summary: "Use a known near-rank-deficient matrix to detect apparently accurate least-squares fits that fail to identify physically important parameters."
date: "2027-01-01T17:40:10-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-lstsq-rank-physical-observable-acceptance/
tags: [NumPy, Python, Linear Algebra, Calibration, Numerical Accuracy]
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
reference_topics: [applications, hardware, benchmarking, reliability]
---

Linear least-squares estimation is common in scientific calibration, inverse problems, reduced-order models and repeated analyses of HPC simulation data. A candidate numerical configuration may return a small least-squares residual and still estimate a physical parameter incorrectly because the observations barely constrain that parameter. Differences in scaling, precision, rank cutoff and math libraries can especially affect decisions near weak singular directions. A performance acceptance procedure needs more than time-to-solution and the number printed in a residual array.

This guide targets NumPy 2.3.5 and the [NumPy 2.3 least-squares API](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.lstsq.html). A deliberately ill-conditioned, synthetic regression executed locally on Python 3.12.16 and NumPy 2.3.5 with CPU library thread settings constrained. No actual instrument calibration, accelerator benchmark or field measurement was performed. The point is to demonstrate rank-dependent rejection when observable accuracy is critical.

## Separate the objective from parameter identifiability

For a tall matrix A of m observations and n coefficients with m greater than n, least squares minimizes the norm of b − Ax. Consider the singular values of A: a large singular value means the matrix strongly maps changes in a corresponding coefficient direction to changes in the observed quantities. A tiny singular value means changes along that direction produce little change in the measured data. Noise in that direction may therefore lead to large coefficient errors even where the observation residual is small.

NumPy's `lstsq` accepts an explicit relative rank cutoff, `rcond`. Singular values below the cutoff times the largest singular value are treated as zero for rank determination. Pin that cutoff in a qualification test; relying on an implicit version-dependent default makes the acceptance contract less clear. The function returns the estimated coefficients, an array of squared residuals where available, its determined rank, and singular values. The residual array is empty in documented situations including deficient rank or insufficient row count. An empty array is not a returned zero residual. Compute the actual residual b − Ax directly, including its norm and the components relevant to the scientific application.

Changing the cutoff is a numerical-model decision, not merely a performance switch. Removing a weak direction may avoid fitting measurement noise, but it may also discard a physical quantity the downstream workflow must estimate. The minimum-norm solution in an underconstrained problem need not correspond to the physically correct parameter vector. Where the scientific owner needs identifiable coefficients, a failed rank/observable test means redesigning measurements, qualifying an explicit prior or regularization, or declaring the parameter indeterminate. Choosing the cutoff that happens to yield a pleasing result after examining the hidden reference is not an independent test.

## Freeze the coordinate system and accuracy contract

Record row weights, parameter units and characteristic scales. Different column units can significantly change the singular spectrum and make an arbitrary cutoff difficult to interpret. If testing a dimensionless scaling, preserve the diagonal scaling map; transform calibrated coefficients back to physical units before comparison and evaluate predictions in the original observation space. Avoid changing both scaling and cutoff in a single candidate. If weighting the observations by uncertainty, define weights and units from the scientific model and preserve both weighted residual and physical prediction metrics.

| Test | Why it is separate |
|---|---|
| Singular spectrum and rank | Which coefficient directions the cutoff retains |
| Original data residual | How well the estimated model fits the measured inputs |
| Coefficient or invariant tolerance | Accuracy of parameters known in a manufactured problem |
| Held-out response | Accuracy of an independent observable required downstream |
| Peak memory and elapsed work | Resource implications for qualifying solutions |

Do not build normal equations merely to make a problem cheaper or easier to implement; in the 2-norm full-column-rank case, the condition number of A-transpose A is the square of A's. Such a formulation changes the numerical error risk. Test any alternative separately against the original system and the same physical acceptance gates.

## Run the known-answer near-singular calibration fixture

Save the following program as `lstsq_rank.py` in an isolated scratch directory. Its synthetic four-by-three matrix has singular values 1, 1 and 10^−8 by construction. The true coefficient vector is fixed at [2, −3, 4], but the observation noise perturbs the third response by 10^−8 and adds a small irreducible error in a fourth row. The weak direction's effect on the observations is tiny; a held-out observable that directly tests the third coefficient makes its physical importance visible. Neither cutoff should pass a held-out absolute error limit of 0.5. These are deliberately constructed decision cases, not forecasts of error on physical instruments.


```python
import numpy as np
# Orthogonal column directions: two strong and one nearly unidentifiable.
A=np.array([[1,0,0],[0,1,0],[0,0,1e-8],[0,0,0]],dtype=float)
x_true=np.array([2.,-3.,4.])
# Perturb weak observation by 1e-8, same magnitude as the weak column.
b=A@x_true+np.array([0,0,1e-8,1e-10])
for cutoff in (1e-12,1e-6):
    x,residuals,rank,s=np.linalg.lstsq(A,b,rcond=cutoff)
    residual=np.linalg.norm(b-A@x)
    heldout=abs(np.array([0.,0.,1.])@(x-x_true))
    print(f"rcond={cutoff:.0e}, rank={rank}, coeff={x.tolist()}")
    print(f"  singular values={s.tolist()}, returned residual count={residuals.size}")
    print(f"  explicit L2 residual={residual:.3e}, held-out error={heldout:.3e}")
    assert residual < 1e-6 and heldout > 0.5
    if cutoff==1e-12:
        assert rank==3 and residuals.size==1 and np.allclose(x,[2,-3,5])
    else:
        assert rank==2 and residuals.size==0 and np.allclose(x,[2,-3,0])
    assert residuals.size == 0 or np.isclose(residuals[0],residual**2,rtol=1e-12,atol=0)
print(f"NumPy {np.__version__}")
print("PASS: cutoff changes effective rank; small residual fails held-out acceptance")
```

The following transcript records the local execution.

```text
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python lstsq_rank.py
rcond=1e-12, rank=3, coeff=[2.0, -3.0, 5.0]
  singular values=[1.0, 1.0, 1e-08], returned residual count=1
  explicit L2 residual=1.000e-10, held-out error=1.000e+00
rcond=1e-06, rank=2, coeff=[2.0, -3.0, 0.0]
  singular values=[1.0, 1.0, 1e-08], returned residual count=0
  explicit L2 residual=5.000e-08, held-out error=4.000e+00
NumPy 2.3.5
PASS: cutoff changes effective rank; small residual fails held-out acceptance
```

A cutoff of 10^−12 retains the weak direction and the corrupted observation produces a coefficient of 5 instead of 4. Raising the cutoff to 10^−6 drops that direction, returning an effective rank of two and the corresponding coefficient of zero. Both residual norms are tiny on the observation scale, but both held-out errors fail the stipulated threshold. The PASS line means that the fixture detected the expected failures, not that either estimate is scientifically acceptable. The empty reported residual array for rank two does not suppress the recomputed residual.

## Extend to scientific workloads and HPC nodes

For a real calibration, freeze a versioned reference design matrix or a manufactured model with known coefficients, an uncertainty model and a held-out dataset or independently known invariant. Distinguish truly independent held-out measurements from rows used to set cutoff, select features or calibrate weights. Avoid fitting the acceptance thresholds to errors observed after testing. Check physically important directions, not only a mean coefficient error that can hide one failed parameter among hundreds of strong ones.

Test full datasets at the same observation weighting and row/column order whenever possible. Compare a predeclared range of cutoffs around the weak singular-value gap and report rank as well as changes in physical predictions. Where the rank fluctuates across candidates, investigate sensitivity to perturbation, duplicate measurements, missing observations or unit scaling before assigning new hardware. A model with no stable scientific decision under the declared noise should be labeled indeterminate rather than represented as a passed benchmark.

If comparing different CPU libraries, explicitly record Python and NumPy versions, linked numerical libraries, dtype, thread variables, CPU placement and memory layout. Record decomposition/fit duration, data preparation, held-out validation time, peak memory and repeated-run variation. The code above is small enough that timing differences would not represent useful node performance. For large dense arrays, memory includes the matrix, right-hand sides, outputs, possible layout copies and solver workspace; the number of input bytes alone underestimates the allocation. An MPI launcher with independent Python calls does not distribute a single dense least-squares matrix. A genuinely distributed solver requires separate verification, not extrapolation from this fixture.

Use the [NumPy/SciPy fixed BLAS solve benchmark](/writing/numpy-scipy-blas-fixed-solve-benchmark/) for thread and resource comparison methods after verifying scientific correctness. The [NumPy reduction accumulator accuracy guide](/writing/numpy-reduction-accumulator-layout-accuracy/) explains a complementary dtype and accumulation concern, and [scikit-learn weighted standardization validation](/writing/scikit-learn-incremental-standardization-weighted-validation/) addresses consistent scaling state.

## Decision and rollback

Accept the faster candidate only when its rank policy is scientifically justified, original-space residuals and held-out observables meet fixed requirements, and measured resources fit the intended allocation. A candidate that fails this decision cannot be redeemed by favorable throughput. If an upgraded environment, cutoff or scaling changes rank or invalidates the held-out observable, isolate the candidate and restore the previous verified environment and input manifest; do not overwrite historical coefficients. Flag a genuine identifiability failure for the scientific owner. No production solver or calibration state needs to change during the acceptance test.

## Primary reference

- [NumPy 2.3: numpy.linalg.lstsq](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.lstsq.html) — rank cutoff, returned residuals, singular values, rank and failure behavior. Accessed January 1, 2027.

Related engineering method: [SciPy LSQR: preserve the physical regularization objective under column scaling](/writing/scipy-lsqr-regularization-scaled-variable-qualification/).
