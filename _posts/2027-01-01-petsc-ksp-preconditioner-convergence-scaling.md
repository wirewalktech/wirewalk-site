---
layout: post
title: 'PETSc: qualify Krylov preconditioners by time to a correct solve'
seo_title: PETSc KSP Preconditioner Scaling and Residual Validation
description: Compare PETSc Krylov preconditioners with fixed matrix and right-hand
  side, true residual checks, setup and solve timing, and MPI placement.
summary: Compare setup cost, iteration count, true residual and elapsed solve time
  on a fixed sparse problem.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/petsc-ksp-preconditioner-convergence-scaling/
tags:
- PETSc
- MPI
- Sparse solvers
- CPU
- Benchmarking
content_type: How-to
domain: HPC application performance
application: PETSc
app_family: open-scientific-applications
---

Increasing MPI ranks can shorten a sparse matrix-vector multiplication without improving the linear solution. The preconditioner can degrade when subdomains become smaller; global inner products can become relatively expensive; and a residual reported by the iterative method may not be the unpreconditioned residual of the final vector. Treat the solution and its mathematical acceptance criteria as the unit of work.

This staging procedure targets the PETSc 3.26 release series, using [KSP options](https://petsc.org/release/manualpages/KSP/KSPSetFromOptions/) and the distributed [two-dimensional Laplacian tutorial](https://petsc.org/release/src/ksp/ksp/tutorials/ex2.c.html). The procedure has been documentation-reviewed, not executed against PETSc hardware here.

## Lock the mathematical problem

Select a symmetric positive definite test system such as the tutorial, with an exact solution. A general production matrix, such as an indefinite saddle-point system, may require GMRES or a structure-aware method rather than conjugate gradients (CG). For each experiment freeze the mesh, physical coefficients, boundary conditions, scalar precision, initial guess, software build and stopping criteria. Record both PETSc version and MPI library.

Build the tutorial from the matching installed source with that PETSc build's compiler, MPI and dependencies. The commands assume the matching executable is already built and staged as `./ex2`; they are not an alternate PETSc installation instruction. Start with a compute allocation of one node with eight physical cores and enough memory for all candidates. Do not add ranks that exceed the reservation.

## Compare the solver on the same matrix

With an approved MPI launcher, execute diagnostic cases in separate run directories. For example, the tutorial accepts `-m` and `-n` as mesh dimensions. The choices below are for the tutorial only; avoid assuming that Jacobi or algebraic multigrid is effective for arbitrary matrices.

```bash
mpiexec -n 4 ./ex2 -m 128 -n 128 -ksp_type cg -pc_type jacobi \
  -ksp_rtol 1e-9 -ksp_converged_reason -ksp_monitor_true_residual \
  -ksp_view -log_view > jacobi-diagnostic.txt
mpiexec -n 4 ./ex2 -m 128 -n 128 -ksp_type cg -pc_type gamg \
  -ksp_rtol 1e-9 -ksp_converged_reason -ksp_monitor_true_residual \
  -ksp_view -log_view > gamg-diagnostic.txt
```

Check actual KSP and PC types and their options, plus whether a library configuration silently overrode a default. CG also requires an appropriate symmetric positive definite preconditioner. Inspect the reported convergence reason; a negative reason is not an accepted solve. The tutorial reports solution error from its manufactured vector. In an application without an exact solution, independently calculate the final norm of b minus Ax relative to the right-hand side, and check a domain quantity such as heat flux or pressure drop against agreed tolerances.

[PETSc's troubleshooting guidance](https://petsc.org/release/faq/) explains why the monitored norm can differ from the true residual. A matrix with an intentional null space needs a consistent right-hand side and correct null-space handling, not merely more iterations.

## Separate diagnostic monitoring from timing

A true-residual monitor adds work, including matrix and vector operations and reductions; remove it from the performance repetitions after the diagnostic confirms correctness. Preserve the convergence reason, final acceptance check and lightweight `-log_view` profiling. Distinguish setup of the preconditioner from repeated solves: for a single right-hand side, total setup plus solve wall time matters; for multiple right-hand sides, report amortized cost with the actual reuse policy. Do not compare reused state against a fresh setup without identifying the difference.

Repeat each accepted candidate at 2, 4 and 8 allocated physical cores using the same matrix. Record per-rank memory, elapsed end-to-end time, number of iterations, setup and main solve events, and cost in allocated core-hours. Alternate run order. Then repeat on a separately selected larger matrix for weak-scaling interpretation, clearly identifying the changed problem.

## Decide whether the change travels

A smaller iteration count alone is not acceptance, and a faster per-iteration time alone does not justify more nodes. If the stronger preconditioner saves iterations but does not recover its setup cost on the actual reuse schedule, keep the simpler preconditioner for that workload. If the time grows across nodes while the matrix and iteration count remain fixed, inspect the PETSc communication events, placement and fabric before changing the numerical method again.

Use the [MPI placement qualification](/writing/benchmark-mpi-placement-before-buying-more-cores/) and [blocked-pair trial method](/writing/test-hpc-benchmarks-with-blocked-pairs/) for the larger run. Archive the previous validated options as rollback; apply new options only to the tested problem class and rerun the numerical gate after any solver or compiler update.

Related engineering method: [PETSc SNES: qualify nonlinear convergence, Jacobians and the intended solution branch](/writing/petsc-snes-nonlinear-branch-jacobian-acceptance/).

Related engineering method: [PETSc Neumann pressure solves: qualify nullspace and source compatibility](/writing/petsc-neumann-nullspace-compatibility-qualification/).
