---
layout: post
title: "PETSc SNES: qualify nonlinear convergence, Jacobians and the intended solution branch"
seo_title: "PETSc SNES: Nonlinear Residual and Jacobian Acceptance"
description: "Use independent residuals, directional Jacobian tests, solution-branch checks and linear/nonlinear accounting to qualify scientific Newton solves."
summary: "A positive nonlinear convergence reason is insufficient when the solution is on the wrong physical branch or the residual is scaled incorrectly."
date: "2027-01-01T18:32:45-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/petsc-snes-nonlinear-branch-jacobian-acceptance/
tags: [PETSc, SNES, Nonlinear Solvers, Jacobian, Benchmarking]
content_type: How-to
domain: HPC application performance
application: PETSc
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A coupled reaction, thermal or finite-element nonlinear problem may report convergence but yield a physically inadmissible solution, a stagnated Newton step or an inadequately balanced residual. PETSc's nonlinear solver library SNES exposes the termination reason and Jacobian comparison facilities. These help distinguish an implementation error from a legitimate mathematical solution or an expensive inner linear solve, but they are not substitutes for application acceptance.

The method targets PETSc's 3.26 release series. Check the exact deployed patch, scalar precision, chosen nonlinear algorithm and options before using the commands. A local NumPy mathematical fixture below was executed; PETSc and MPI were not installed in that fixture environment, so the PETSc commands are a proposed documented procedure, not executed cluster work.

## Separate numerical and physical acceptance

For a nonlinear system F(x)=0, Newton's linearization at x is J(x)δ=-F(x). An iteration may satisfy the solver's configured stop conditions without establishing that each physical equation is within engineering tolerance. The positive SNES termination reasons distinguish residual-based conditions from a small relative change in x, among other possibilities; [SNESConvergedReason](https://petsc.org/release/manualpages/SNES/SNESConvergedReason/) defines the reason families. A small Newton step is not a proof that the balance equations are sufficiently small. Check the reason returned after `SNESSolve`, reject negative reasons, and require a separate application residual audit even for positive ones.

Define the physical constraints and units, choose a stable residual scaling for each field, and record the initial state and forcing. A coupled temperature-displacement formulation may require both energy and force balances. For a manufactured problem, prescribe the known state and derive compatible forcing independently of the implementation under test. For a problem with multiple equilibria, specify the admissible branch (possibly using continuation, a physical sign condition, or a conserved quantity). A zero residual alone cannot disambiguate roots.

## Prove that the Jacobian is a derivative

The PETSc [sequential two-variable SNES tutorial](https://petsc.org/release/src/snes/tutorials/ex1.c.html) includes a polynomial system. Without using its alternate hard problem, the two equations are equivalent to:

- F₀(a,b) = a² + ab − 3.
- F₁(a,b) = ab + b² − 6.

Both (1,2) and (−1,−2) are roots. The Jacobian rows are (2a+b, a) and (b, a+2b). A mathematical acceptance test demanding the positive root must reject the other root despite a zero residual.

For a deterministic small perturbation direction v, compare J(x)v against [F(x+hv)−F(x−hv)]/(2h). The discrepancy has truncation and rounding contributions; vary h over a reasonable precision-scaled range for real application tests. Use multiple directions, include coupled cross-field perturbations, and sample the initial and intermediate states where F is differentiable. A projection or active-set discontinuity requires interpretation of the derivative notion being tested.

Save as `nonlinear_math.py`. The script independently evaluates both roots and intentionally deletes a cross derivative. It uses no PETSc calls.

```python
import numpy as np
def F(x):
    a,b = x
    return np.array([a*a+a*b-3, a*b+b*b-6])
def J(x):
    a,b = x
    return np.array([[2*a+b,a],[b,a+2*b]])
x = np.array([1.,2.])
v = np.array([0.6,0.8])
eps=1e-6
fd=(F(x+eps*v)-F(x-eps*v))/(2*eps)
good=np.linalg.norm(fd-J(x)@v)
badJ=J(x).copy(); badJ[1,0]=0
bad=np.linalg.norm(fd-badJ@v)
print(f"NumPy {np.__version__}")
print(f"root residual={np.linalg.norm(F(x)):.3e}, alternate root residual={np.linalg.norm(F(-x)):.3e}")
print(f"Jacobian directional error={good:.3e}, damaged Jacobian error={bad:.3e}")
assert np.linalg.norm(F(x)) == 0 and np.linalg.norm(F(-x)) == 0
assert good < 1e-8 and bad > 1
print("PASS: exact roots and derivative check; damaged Jacobian rejected")
```

Actual local result in Python 3.12.16:

```text
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python nonlinear_math.py
NumPy 2.3.5
root residual=0.000e+00, alternate root residual=0.000e+00
Jacobian directional error=5.119e-10, damaged Jacobian error=1.200e+00
PASS: exact roots and derivative check; damaged Jacobian rejected
```

This is an algebra and derivative-check regression only. The two zero residuals explain why a root uniqueness or branch gate belongs in the acceptance workflow. The large damaged-Jacobian discrepancy is the negative control; a single direction cannot certify a full large sparse Jacobian. The tolerances are for this unit-scale double-precision fixture.

## Proposed PETSc acceptance procedure

Use an isolated, approved installation of the PETSc 3.26 series and its matching tutorial source/build. The ex1 tutorial is sequential. Build the example with your established PETSc build conventions and invoke its executable in the private directory (not an arbitrary `ex1` from PATH). Verify the local `-help` options first. Do not change a production solver's tolerances, preconditioners or matrix setup.

```sh
./ex1 -help
./ex1 -snes_converged_reason -snes_monitor -snes_atol 1e-10 -snes_rtol 1e-10 -snes_stol 0 -snes_max_it 50 -snes_monitor_solution ascii -snes_test_jacobian
./ex1 -snes_converged_reason -snes_monitor -snes_atol 1e-10 -snes_rtol 1e-10 -snes_stol 0 -snes_max_it 50 -log_view
```

These proposed commands use the example's default (not hard) problem. The absolute and relative tolerances shown suit an initial unit-scale, real double-precision regression; replace them with justified scaling in the application. A zero step threshold disables positive-threshold stagnation acceptance through that particular test, not every possible alternative stop mechanism. The documented Jacobian test compares an assembled user Jacobian with a finite-difference approximation; test this separately from timed measurements. The diagnostic solution monitor displays approximate vectors at each iteration. Use the application to record the final solution vector at adequate precision (for example, with a suitable `VecView` viewer after `SNESSolve`) and independently recompute both residual equations; do not rely on rounded console values for a tight tolerance. Do not treat the monitor as independent evidence.

For a representative distributed problem, start with a manufactured solution and fixed mesh/partition. At each solve verify fieldwise residuals, constraint violations and branch observables, along with the explicit termination reason. Re-run on two approved rank layouts to catch inconsistent ghost updates and partition-sensitive global reductions. A one-rank derivative agreement does not prove correctness of inter-rank matrix entries. Record PETSc build identifiers, options, precision, MPI library and input/partition manifests.

| Measurement | Diagnostic use |
|---|---|
| Nonlinear iterations and F evaluations | Identify costly backtracking or extra nonlinear steps |
| Assembly/Jacobian setup and preconditioner setup | Separate expensive construction from iteration cost |
| Linear iterations and solve timing inside outer solves | Identify harder linearizations or inefficient inner tolerances |
| Independently recomputed residual and physical quantities | Prevent a misleading performance comparison |
| Wall clock, maximum rank memory, allocation | Compare resources at an equivalent solution |

A diagnostic finite-difference Jacobian test can be far more expensive than ordinary execution and is not included in the performance run. Inspect the application configuration and PETSc log summaries to identify actual stages; do not equate the reported KSP residual with an application-level nonlinear balance. Reuse Jacobians or preconditioners only after confirming the same approved branch and residual gates under the proposed policy.

Stop a candidate that reports divergence, invalid physical constraints, wrong branch or unacceptable cross-field derivative error. Retain the verified initial state, formulation, Jacobian assembly and runtime options; restore the last accepted candidate rather than loosening tolerances to manufacture convergence. For the linear-solver phase see [PETSc KSP preconditioner convergence and scaling](/writing/petsc-ksp-preconditioner-convergence-scaling/) and the [MPIAIJ allocation qualification guide](/writing/petsc-mpiaij-preallocation-assembly-qualification/), which address independent linear error and sparse assembly costs respectively.

## Primary references

- PETSc 3.26 release series: [SNES example ex1](https://petsc.org/release/src/snes/tutorials/ex1.c.html), [SNESGetConvergedReason](https://petsc.org/release/manualpages/SNES/SNESGetConvergedReason/), [SNESConvergedReason](https://petsc.org/release/manualpages/SNES/SNESConvergedReason/), [SNESSetTolerances](https://petsc.org/release/manualpages/SNES/SNESSetTolerances/), and [SNESTestJacobian](https://petsc.org/release/manualpages/SNES/SNESTestJacobian/), [SNESMonitorSolution](https://petsc.org/release/manualpages/SNES/SNESMonitorSolution/) and [VecView](https://petsc.org/release/manualpages/Vec/VecView/).
- Accessed January 1, 2027; release-page patch labels varied between 3.26.2 and 3.26.3 during review. Verify the locally installed patch's options before executing.

Related engineering method: [PETSc TS: qualify terminal time before comparing transient solver cost](/writing/petsc-ts-terminal-time-policy-qualification/).
