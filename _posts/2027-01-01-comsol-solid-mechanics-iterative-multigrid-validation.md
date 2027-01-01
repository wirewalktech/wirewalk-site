---
layout: post
title: "COMSOL Solid Mechanics: validate iterative multigrid before scaling a 3D solve"
seo_title: "COMSOL Solid Mechanics GMRES and Multigrid Validation"
description: "Compare direct PARDISO and iterative GMRES for a 3D structural model in COMSOL 6.3, with controlled preconditioning, memory and accuracy gates."
summary: "Test a direct reference, geometric multigrid and a suitable smoother on the same structural discretization before committing to larger hardware."
date: "2027-01-01T09:20:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/comsol-solid-mechanics-iterative-multigrid-validation/
tags: [HPC, COMSOL, Solid Mechanics, GMRES, Multigrid, Memory, Performance]
content_type: How-to
domain: HPC application performance
application: COMSOL Multiphysics
app_family: commercial-simulation
---

When a three-dimensional structural simulation runs out of memory, adding processor sockets or buying distributed capacity may not be the first architectural decision. A direct factorization and a preconditioned iterative solve have different memory and convergence behavior. Switching methods can change the required hardware, but a linear solver stopping criterion alone does not guarantee an acceptable engineering result.

The COMSOL Multiphysics 6.3 Solid Mechanics documentation identifies PARDISO as the default direct solver for 3D structural models and describes suggested GMRES iterative configurations for qualifying study types. It distinguishes geometric multigrid for quadratic and higher-order displacement discretizations from algebraic multigrid for linear displacement discretizations. This procedure compares solver configurations within a fixed quadratic-displacement 3D model. It is a vendor-documented test plan, not a report of COMSOL performance measurements.

## Prepare the controlled problem

Use a licensed 6.3 staging installation, a stationary elastic structural model with sufficient constraints and established engineering reference quantities, and an allocated node with stable CPU count and memory. Confirm that load paths and any rigid-body degrees of freedom are handled physically. Avoid starting this exercise with contact, nonlinear material evolution or difficult multiphysics couplings: those may require additional solver decisions that this first experiment does not isolate.

Save the original MPH file read-only and clone it for each run. Record study, geometry and mesh revision, shape functions, number of degrees of freedom, material parameters, loads and constraints, linear solver configuration and tolerances. Store the relevant probe quantities and result evaluation dataset. Fix the CPU count, CPU affinity where administered by the site, memory allocation, scratch path, solver logging, and result-save policy.

Choose two mesh sizes: one that fits the direct solver and resembles the target model's conditioning and element type, and a separately fixed target-size mesh. For each mesh, keep the discretization identical across solver runs. Changing displacement polynomial order changes the numerical problem as well as the solver recommendation; it invalidates a simple performance comparison.

## Compare solver configurations, not mesh changes

In the Solver Configurations tree for the study, inspect the active stationary solver and its fully coupled linear solver. Store the original configuration. The 6.3 Solid Mechanics solver guidance describes suggested iterative solvers that can be enabled instead of the default direct solver. Exact tree labels can depend on the generated study; do not overwrite unrelated study steps.

| Candidate | Solver on the fixed quadratic mesh | Purpose |
| --- | --- | --- |
| D | Direct PARDISO | Numerical and resource reference |
| G | Suggested GMRES with geometric multigrid | Test the iterative alternative |
| L | GMRES with geometric multigrid; SOR Line smoother instead of SOR where suitable | Test smoother sensitivity for a slender geometry |

The Solid Mechanics documentation specifically discusses SOR Line as a possible improvement for slender geometries relative to the default SOR smoother. Select L only where the model geometry and solver tree justify it, and retain the actual changed pre/post-smoother settings in the record. Do not mix hypothetical AMG and GMG configurations without checking their enabled discretization and model support.

If the displacement discretization was changed before the test, follow the COMSOL recommendation to regenerate the default solver configuration as appropriate, then inspect and re-record it. That regenerated study is a new baseline, not another row in the fixed-mesh matrix.

Set the accepted study error tolerance and the iterative termination criteria in advance. Save all solver logs, including iteration progression, warnings, total analysis duration, and matrix/preconditioner setup and solve phases when reported. Record peak node/job memory and scratch usage through authorized job accounting, rather than interpreting a tool's instantaneous process memory as the total. Repeat each condition where resources allow, with separate working files and alternating order.

## Check engineering equivalence

Export the same displacement probes, resultant reactions and selected stress quantities from each converged solve. Check force and moment balance using the actual applied loads and constraints; include a high-priority quantity used in the design, such as deflection at a specified point or section-averaged stress. Avoid using a point stress at a known singularity as the only numerical acceptance quantity.

Define both absolute and relative tolerances before testing, including a sensible absolute floor for nearly zero quantities. Examine residual or convergence information from the solver and log warnings. A fast iterative attempt that terminates abnormally, stalls, or leaves unacceptable observable differences is not an accepted solve. If the direct solver cannot fit the target-size mesh, document that capacity failure and use the smaller direct reference plus a planned mesh/convergence study to qualify the target; do not claim target-size agreement against an uncomputed reference.

## Make the cluster sizing decision

Compare elapsed time and peak memory per accepted solution. Iterative memory savings may make a single memory-rich node preferable to distributed direct factorization. Conversely, unstable preconditioner convergence or rapidly growing iteration counts across mesh refinement can justify retaining the direct method.

This is a same-node experiment. A distributed COMSOL study is a separate configuration and entitlement question; don't extrapolate network speedup from these results. Check the vendor's cluster documentation before changing process or node count and repeat the correctness gate on that layout.

Rollback consists of reopening the untouched model or restoring the saved direct solver configuration and repeating the reference checks. No global solver defaults or production scheduler settings need changing.

## References and related guidance

- [COMSOL 6.3 Solid Mechanics: solver settings for structural mechanics analyses](https://doc.comsol.com/6.3/doc/com.comsol.help.sme/sme_ug_modeling.05.208.html)
- [COMSOL 6.3: shared-memory parallelism](https://doc.comsol.com/6.3/doc/com.comsol.help.comsol/comsol_ref_running.38.24.html)
- [COMSOL parametric sweep allocation guide](/writing/comsol-cluster-parametric-sweep/) — separate independent sweep throughput from a single-model solver decision.
- [Test HPC solver NUMA and first-touch placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/)
