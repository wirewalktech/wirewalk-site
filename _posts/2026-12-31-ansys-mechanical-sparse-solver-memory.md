---
layout: post
title: "Ansys Mechanical sparse solver: size memory and scratch before scaling"
seo_title: "Ansys Mechanical Sparse Solver Memory and Scratch Sizing"
description: "Distinguish in-core and out-of-core factorization for Mechanical APDL, inspect solver memory output and compare CPU, RAM and scratch configurations."
summary: "Use solver-reported memory, actual factorization behavior and result tolerances to decide between a memory-rich node and distributed resources."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ansys-mechanical-sparse-solver-memory/
tags: [HPC, Ansys Mechanical, APDL, CPU, Storage, NUMA, Performance]
content_type: How-to
domain: HPC application performance
application: Ansys Mechanical
app_family: commercial-simulation
---

A Mechanical APDL sparse direct solve can move from a compute-heavy phase to an I/O-heavy phase when its matrix factors no longer fit in allocated memory. Increasing the number of cores without identifying the memory mode may simply increase scratch contention. The relevant unit of work is an accepted finite element result with the specified load steps, tolerances and output.

This guide follows the Ansys 2025 R2 Mechanical APDL performance and command references. It describes a staged test for a Mechanical model using the MAPDL sparse direct solver. Confirm that solver and release in the actual Workbench solver output. No production-cluster measurement is represented here.

## Establish the matrix and memory requirements

Freeze the model input, element formulations, mesh, material and contact settings, load sequence, solver tolerances and result-write settings. Retain the existing solver input and every output file for comparison. Record degrees of freedom, matrix symmetry, analysis type and whether the solver is shared-memory or distributed-memory. Matrix fill-in depends on connectivity and equation ordering, so two models with the same degree count need not require equal memory.

The vendor's performance guide describes approximate memory and I/O requirements per million degrees of freedom. Use those estimates to choose an initial resource class, then replace them with requirements reported for the actual matrix. A factorization sized for an earlier linear model may become insufficient with changed contact behavior or a different nonlinear configuration.

Run a baseline with the default memory strategy. Preserve the reported in-core and out-of-core requirements, allocation actually obtained, solver phase timings, and peak memory for the whole job and each node. A requested in-core configuration alone does not establish that the factors remained in RAM.

## Inspect the solver mode and performance summaries

The 2025 R2 command reference places the memory option in the second argument field. For an approved diagnostic copy of the MAPDL input, select the relevant command in the solution processor. The following are alternative configurations, to be used separately.

```text
BCSOPTION,,DEFAULT,,,,PERFORMANCE
```

Use that command for the shared-memory sparse solver. For the distributed-memory sparse solver, the equivalent diagnostic configuration is:

```text
DSPOPTION,,DEFAULT,,,,PERFORMANCE
```

Both select the default memory strategy and request additional performance output. The command reference describes `INCORE` and `OUTOFCORE` as alternate memory options. Test `INCORE` only after the recorded requirement fits the memory granted to the job with room for the assembly and other processes. In-core allocation can fail and fall back to out-of-core behavior. Inspect what occurred in output.

Use the normal command-snippet mechanism appropriate to your Workbench application or a controlled MAPDL deck. Never apply an override blindly to a production input. Preserve the original deck and logs as a rollback point.

## Run a memory and storage sensitivity matrix

| Variant | Resource change | What to verify |
|---|---|---|
| A | Existing node and default memory behavior | Actual mode and elapsed time |
| B | Memory-rich node, same core count | In-core eligibility and memory headroom |
| C | Distributed allocation, same total cores | Per-node memory balance, scratch placement and communication |
| D | Approved faster scratch for required out-of-core solving | I/O duration, bytes and sustained storage load |

Use one independent run directory per attempt. If distributed ranks access separate local NVMe devices, verify scratch and durable result staging for every host. If scratch is shared, include concurrent read/write behavior and throughput variation. A fast isolated storage test is insufficient to predict a congested filesystem.

Record job-wall elapsed time, per-factorization time, number of factorization and triangular-solve phases, allocated memory and measured job RSS where available, scratch high-water mark and completed-result size. On Linux, use `df -h` against the actual scratch mount before launch. Use scheduler accounting and authorized node telemetry to capture memory pressure and I/O; distinguish shared file cache from job RSS.

## Promote only a validated solve

Compare nodal displacements, reaction forces, stress measures at specified locations, load-step convergence and the required result files. Set tolerances appropriate to the engineering use before measuring.

If variant B makes factorization faster but leaves insufficient memory for other work, it is an operational failure. If more distributed ranks reduce factorization time while increasing scratch time, evaluate total cost per accepted model. Preserve the smallest reliable memory request with headroom under a representative workload mix and revert the option if the solver output contradicts the expected memory mode.

## Primary documentation

- [Ansys Mechanical APDL 2025 R2 Performance Guide](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/pdf/ANSYS_Mechanical_APDL_Performance_Guide.pdf)
- [BCSOPTION command reference](https://ansyshelp.ansys.com/public/views/secured/corp/v252/en/ans_cmd/Hlp_C_BCSOPTION.html)
- [DSPOPTION command reference](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_cmd/Hlp_C_DSPOPTION.html)
