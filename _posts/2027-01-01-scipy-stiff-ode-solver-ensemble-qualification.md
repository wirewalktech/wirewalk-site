---
layout: post
title: "SciPy stiff ODEs: qualify RK45, BDF and Radau before sizing an ensemble"
seo_title: "SciPy solve_ivp Stiff ODE Benchmark: RK45, BDF, Radau and Sparse Jacobians"
description: "Use an analytic multiscale ODE fixture to compare adaptive solvers, capture work counters, and validate sparse Jacobians before estimating HPC ensemble capacity."
summary: "Separate trajectory accuracy, stiffness, Jacobian work and per-case resource cost when qualifying scientific ODE ensembles."
date: '2027-01-01T10:26:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-stiff-ode-solver-ensemble-qualification/
tags: [SciPy, Python, Ordinary Differential Equations, Numerical Methods, HPC]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
---

A chemical kinetics or thermal-transient ensemble may spend most of its allocation resolving a small fraction of parameter sets. An explicit integrator can be held to very short steps by quickly decaying modes even if the observable of interest evolves slowly. An implicit integrator may instead spend its time factoring Jacobians. Increasing the worker count can conceal this imbalance while making per-node memory pressure worse.

SciPy 1.17.0's [solve_ivp reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.integrate.solve_ivp.html) describes the explicit RK45 method, implicit BDF and Radau methods, analytic or sparse Jacobian input for the latter two, and returned work counters. It recommends implicit methods for stiff problems. This article is a comparison procedure, not a declaration that a particular method always wins. The fixture was executed locally with Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. No production chemistry or distributed ensemble was run.

## Control the trajectory acceptance gate

Use the same equations, starting state, parameter table, time interval, event definitions and output grid. Do not compare one solver's sparse reporting grid with another's full-history output. Set tolerances according to units and useful error budgets: quantities near zero frequently require an absolute tolerance, while large quantities may be adequately governed by a relative tolerance. SciPy's tolerances control estimated local error; acceptance of a scientific observable requires a separate check.

An initial gate can use independent, exponentially decaying variables with different decay rates. Each component has an analytic solution, allowing errors to be measured throughout the trajectory rather than only at the endpoint. Its diagonal Jacobian is exact and sparse. The fixture uses 16 state variables with rates spanning three orders of magnitude on a normalized time interval. It is not representative of coupled reaction kinetics or nonlinear constraint dynamics.

## Run the small comparison

Save as `ode_gate.py`. The same requested error control is passed to all three methods, and their actual trajectory accuracy is checked independently against the manufactured solution. The independent normalized-error threshold is specific to these artificial equations.

```python
import numpy as np
import scipy
from scipy.integrate import solve_ivp
from scipy.sparse import diags

rates=np.geomspace(1.0,1000.0,16)
times=np.unique(np.r_[0.,np.geomspace(1e-5,1.,121)])
initial=np.ones(rates.size)
exact=np.exp(-rates[:,None]*times[None,:])
jac=diags(-rates,format="csc")
print(f"SciPy {scipy.__version__}; states={rates.size}; samples={times.size}")
for name in ("RK45","BDF","Radau"):
    opts={} if name=="RK45" else {"jac":jac}
    sol=solve_ivp(lambda t,y:-rates*y,(0.,1.),initial,method=name,
                 t_eval=times,rtol=1e-7,atol=1e-10,**opts)
    assert sol.success and sol.status==0
    assert np.array_equal(sol.t,times) and np.isfinite(sol.y).all()
    scaled=np.max(np.abs(sol.y-exact)/(1e-8+1e-5*np.abs(exact)))
    assert scaled<=1
    print(f"{name}: nfev={sol.nfev}, nlu={sol.nlu}; trajectory: PASS")
```

Local execution with library thread counts limited to one:

```console
$ export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
$ python ode_gate.py
SciPy 1.17.0; states=16; samples=122
RK45: nfev=2498, nlu=0; trajectory: PASS
BDF: nfev=930, nlu=82; trajectory: PASS
Radau: nfev=3339, nlu=56; trajectory: PASS
```

In the fixture, BDF used fewer reported right-hand-side evaluations than RK45, but incurred LU work. Radau performed even more right-hand-side evaluations than RK45. These counts are workload-specific; they are not timings or comparable cost units. LU work on a small diagonal matrix may be trivial but expensive on a large sparse coupled problem. The reported counters should not be converted directly to node cost. No timing or large-system memory measurement was made.

## Test analytic Jacobians against finite differences before scaling

On a small representative nonlinear problem, compare each component of the analytic Jacobian applied to a test direction with a finite-difference directional derivative of the right-hand side; choose a perturbation scale appropriate to the variable units and inspect sensitivity to that choice. Validate the actual sparsity structure over all scientifically relevant states. A zero asserted in a sparsity mask means that dependency must always be absent; an incorrect zero can change solver behavior. When specifying an actual Jacobian, SciPy ignores the separate finite-difference sparsity mask.

Run qualified candidates at a common output accuracy, then perform a tolerance refinement study. Include event occurrence and event-time error where relevant: multiple zero crossings within a solver step can go unobserved. For a known oscillatory event or threshold crossing, verify the event list and bound the maximum step based on the physics. Compare conservation balances, nonnegative concentrations where physically required, constraints and relevant integral observables against a reference. An apparently successful numerical integration may still violate physical requirements.

## Acceptance on a staging allocation

Use single-case fresh processes first, measuring solve wall time and peak resident memory separately from output serialization. Observe the same input cases with one and multiple workers per node, record p50/p95 case time across a fixed campaign, and inspect outliers. Stratify cases by stiffness indicator or solver work; a uniform case distribution can be misleading. For cases with missed events, invalid solutions or solver failures, report them explicitly and exclude them from valid throughput.

A sparse Jacobian can reduce storage relative to a dense one but its factors may fill substantially. Capture the actual peak memory under the allocation and leave room for concurrent case processes. Hold fixed the parameters, executable and node placement until candidate solver results are qualified. Revert to the last qualified method if domain checks fail during rollout.

Related: [SciPy sparse LU ordering and fill](/writing/scipy-superlu-column-ordering-fill-acceptance/), [NumPy and SciPy BLAS benchmarking](/writing/numpy-scipy-blas-fixed-solve-benchmark/), and [scientific computing guides](/applications/scientific-computing/).

Related engineering method: [SciPy matrix exponential actions: qualify conservation and time-grid identity](/writing/scipy-matrix-exponential-action-conservation/).
