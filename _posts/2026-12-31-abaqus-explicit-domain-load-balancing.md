---
layout: post
title: "Abaqus/Explicit performance: domain counts and dynamic load balancing"
seo_title: "Abaqus/Explicit Domain Decomposition Load Balancing Guide"
description: "Isolate the effect of over-decomposition and dynamic load balancing in Abaqus/Explicit 2026 while preserving explicit dynamics result validity."
summary: "Diagnose localized contact workloads and compare equal-CPU domain strategies before scaling explicit dynamics to more nodes."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/abaqus-explicit-domain-load-balancing/
tags: [HPC, Abaqus Explicit, FEA, MPI, CPU, Performance]
content_type: How-to
domain: HPC application performance
application: Abaqus/Explicit
app_family: commercial-simulation
---

Explicit dynamics solves advance through small physical time increments. In an impact or forming simulation, the computationally expensive regions can change as contact and deformation progress. An initially reasonable spatial decomposition may later leave some processors waiting on heavily loaded domains.

Abaqus/Explicit 2026 can assign several domains to a CPU process and periodically redistribute work using dynamic load balancing. The tradeoff is more domain boundaries and redistribution overhead. The documented method below isolates that tradeoff on one compute node before attempting cluster-wide scaling. It is a test plan, with performance results awaiting execution on an authorized solver installation.

## Choose the right comparison window

Use an impact, evolving contact or coupled model only if it is appropriate for the engineering question and compatible with the documented dynamic balancing feature. Retain a fixed mesh, materials, boundary conditions, contact settings, mass-scaling controls, precision, physical end time and output frequency. The expensive interval must include the relevant contact or deformation event.

Prepare an input deck or a model snapshot approved for testing. A short initial run may establish startup correctness but miss the imbalance that develops later. Choose a timed interval long enough to include the characteristic transition, or use full event simulation time as the primary acceptance metric.

Record the mass and energy histories, kinetic and internal energy, contact force and displacement curves at predetermined locations, and relevant element failure behavior. Select tolerances with the model owner before optimizing. Never reduce the modeled event duration or relax physics to improve a performance score.

## Separate decomposition count from redistribution

Abaqus 2026's execution procedure documents the domain count and dynamic load balancing controls. When using explicit domain-level parallel execution, the domain count must be divisible by the CPU count. The 2026 guide identifies unsupported combinations with dynamic balancing, including hybrid execution, selective subcycling, co-simulation and predefined fields read from a results file. Check the installed release and model compatibility first.

Inside identical single-node 16-core staging allocations, run the following as independent jobs with fresh work directories. These CPU-only commands select one thread per MPI process.

```bash
abaqus job=base16 input=event.inp cpus=16 threads_per_mpi_process=1 parallel=domain interactive
```

```bash
abaqus job=over32fixed input=event.inp cpus=16 threads_per_mpi_process=1 parallel=domain domains=32 dynamic_load_balancing=off interactive
```

```bash
abaqus job=over32balanced input=event.inp cpus=16 threads_per_mpi_process=1 parallel=domain domains=32 dynamic_load_balancing=on interactive
```

The initial baseline lets the application choose domain count. Confirm it in the run record. The second job is a deliberately diagnostic control: the execution reference permits turning balancing off, but the parallel-execution guide recommends letting Abaqus choose domains when balancing is off. Use that control only if the installed solver accepts the settings and confirms the intended 32 domains without redistribution. The third holds the requested domain count fixed while enabling balancing. If the baseline chooses a different count from what you expected, keep the observed count alongside both candidates.

Confirm actual CPU and MPI placement. Do not add a multi-node job with different hardware into this three-way comparison.

## Inspect domain allocation and elapsed work

The software exposes per-domain element and node sets named `domain_n`. Inspect the sets in Abaqus/CAE to determine whether the expensive contact regions are split usefully. Inspect the diagnostic and status records for completion, stable time increment behavior and any warnings. Keep the output database and all solver logs.

Record active simulation time achieved, total number of increments, elapsed wall time across the complete workflow, peak memory and allocated CPU-hours. Compare elapsed time for fixed portions of simulated physical time across each candidate. Report total time to an accepted outcome as well. A shorter elapsed interval that advances less physical time has completed less work.

If fixed over-decomposition is slower but enabling dynamic balancing makes it faster, the result supports redistribution for that workload. A model with uniform work may gain nothing from extra domains because the larger number of boundaries still costs communication.

## Validate and preserve the qualified configuration

Repeat the entire event and use the established result checks before promoting the balancing mode. Parallel decompositions can change floating-point evaluation order; compare engineering quantities using explicit tolerances. Keep the job's successful predecessor as the rollback choice. A restart uses the original analysis domain count, so treat a changed count as a new analysis. Do not use restart behavior to claim one candidate completed a different amount of work faster.

Only after local mode qualification should you measure cross-node MPI runs with a scheduler-derived host configuration and fixed model inputs. Test fabric sensitivity separately from domain-count and balancing changes.

## Primary documentation

- [Abaqus 2026 parallel execution in Abaqus/Explicit, Dassault Systèmes documentation hosted by Virginia Tech](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEEXCRefMap/simaexc-c-parallelexecution.htm)
- [Abaqus 2026 execution procedure options](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEEXCRefMap/simaexc-c-analysisproc.htm)
