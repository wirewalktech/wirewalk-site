---
layout: post
title: "Benchmark OpenFOAM pressure solvers at matched CFD convergence"
seo_title: "OpenFOAM v13: Pressure Solver, GAMG and PCG Performance"
description: "Compare pressure-equation solver and preconditioner performance in OpenFOAM v13 while preserving mesh integrity, convergence targets and flow observables."
summary: "Use a fixed decomposition to isolate pressure-solver cost and decide whether algorithm changes or additional MPI resources will help."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/openfoam-pressure-solver-convergence-cost/
tags: [OpenFOAM, CFD, GAMG, PCG, MPI, HPC, Performance]
content_type: How-to
domain: HPC application performance
application: OpenFOAM
app_family: open-scientific-applications
---

A pressure solve that takes fewer iterations does not automatically deliver a faster, acceptable CFD result. Increasing rank count can make coarse-grid communication increasingly important. Changing stopping criteria can conceal a numerical regression. Evaluate the pressure linear solver under a fixed decomposition before deciding whether the cluster needs more cores, more memory bandwidth or different networking.

This guide uses the OpenFOAM Foundation v13 distribution and its [fvSolution reference](https://doc.cfd.direct/openfoam/user-guide-v13/fvsolution), which documents linear solvers, tolerances and multigrid controls. Commands and dictionary settings are proposed experiments. No solver or mesh benchmark has been run for this guide.

## Prepare comparable pressure problems

Begin with a validated, copied incompressible-fluid case with a pressure field named `p`, a known accepted mesh and a bounded run interval. Fix all boundary conditions, physical inputs, `fvSchemes`, time-step controls and PIMPLE corrector configuration. Keep the output interval constant. Establish permitted residuals, continuity error and scientific quantities of interest, such as mass-flow balance, pressure drop or forces. A small algebraic residual alone cannot establish physical accuracy.

Use a separate staging directory for each candidate. Run the installed mesh checker before partitioning, and preserve its log:

```bash
checkMesh -case "$case_dir" > mesh-check.log 2>&1
```

Confirm successful execution and inspect all reported quality diagnostics against the case's established mesh criteria. Keep the original mesh and decomposition dictionary unchanged. Reuse the validated partitioning method and number of MPI ranks in each candidate. Choose an appropriate starting count such as eight ranks if that count fits the mesh and allocation.

## Match the pressure solve criteria

In the existing `system/fvSolution` dictionary, edit only the pressure entries inside `solvers`. An illustrative pair of pressure configurations for a case with a **symmetric positive-definite** pressure matrix is shown below. These numeric tolerances are test-design values; adopt the science owner's specified targets.

Start with preconditioned CG:

```text
p
{
    solver          PCG;
    preconditioner  DIC;
    tolerance       1e-8;
    relTol          0;
}
pFinal
{
    $p;
}
```

The candidate uses geometric-algebraic multigrid:

```text
p
{
    solver          GAMG;
    smoother        DICGaussSeidel;
    tolerance       1e-8;
    relTol          0;
}
pFinal
{
    $p;
}
```

PCG requires a suitable symmetric system. Reject the first option if matrix characteristics are incompatible. Preserve pressure-reference treatment, other linear-solver fields and corrector configuration. Setting the relative tolerance to zero removes its early-stopping path in this test, while any iteration cap still applies. Watch for solves that reach a cap before target convergence. For controlled production settings where intermediate pressure solves use looser criteria and the final solve tighter ones, compare both candidates at the same intermediate and final criteria in a separate experiment.

Use the existing validated MPI environment and decomposition, with eight tasks reserved and the appropriate `foamRun` module already configured:

```bash
mpirun -np 8 foamRun -case "$case_dir" -parallel > solve.log 2>&1
```

Substitute the approved site launcher when necessary. Check exit status, log completeness and scientific output.

## Interpret timings that include actual solution work

Use a representative interval spanning enough time steps to encounter pressure corrections and output. Capture full solver logs, including iteration counts, initial and final residuals, continuity errors and elapsed time. Retain pressure and velocity field comparisons rather than relying solely on residuals. Compare repeat runs in the same resource class.

| Observation | Follow-up |
| --- | --- |
| Fewer pressure iterations, longer wall time | Inspect multigrid setup, coarse-level reductions and overall communication. |
| Similar elapsed time, different residual target attainment | Reject as an unmatched comparison until convergence is aligned. |
| Greater rank count, declining parallel efficiency | Profile pressure exchanges, coarse work and rank imbalance separately. |
| Lower residuals, changed mass-flow balance or forces | Investigate numerical behavior before recommending the launch configuration. |

If GAMG passes, test one hierarchy control at a time using documented settings such as `nCellsInCoarsestLevel` and `cacheAgglomeration`. On a dynamic mesh, include representative changes to the mesh and any hierarchy rebuild cost. Establish scientific acceptance anew for each setting.

Compare wall time per accepted simulation interval and allocated core-hours rather than iterations as a proxy for performance. Keep the existing baseline dictionary for rollback. Then scale the winning settings across the intended node counts and separate the benefit of solver tuning from the cost of a larger allocation.

**Primary sources:** [OpenFOAM Foundation v13 solution control](https://doc.cfd.direct/openfoam/user-guide-v13/fvsolution), [v13 parallel execution](https://doc.cfd.direct/openfoam/user-guide-v13/running-applications-parallel).

[Related decomposition and parallel I/O procedure](/writing/openfoam-domain-decomposition-io-acceptance/).

Related method: [OpenFOAM signed boundary flux conservation qualification](/writing/openfoam-signed-boundary-flux-qualification/).
