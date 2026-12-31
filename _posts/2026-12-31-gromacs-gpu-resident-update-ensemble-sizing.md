---
layout: post
title: "GROMACS GPU-resident update and ensemble sizing"
seo_title: "GROMACS 2025.4: GPU-Resident Update vs CPU Update"
description: "Compare GPU-resident integration with CPU updates in GROMACS 2025.4, then size concurrent molecular dynamics replicas by valid trajectories per GPU-hour."
summary: "Isolate coordinate update placement and then test node throughput when several independent simulations compete for GPU and CPU resources."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/gromacs-gpu-resident-update-ensemble-sizing/
tags: [GROMACS, Molecular Dynamics, GPU, CUDA, SYCL, Benchmarking, HPC]
content_type: How-to
domain: HPC application performance
application: GROMACS
app_family: open-scientific-applications
---

A GPU that integrates a trajectory can be fast while most of the workstation or cluster node sits idle. It can also be the bottleneck when many small, independent trajectories compete for device time. A useful GROMACS capacity test asks two questions separately: how fast can a representative simulation finish, and how many accepted trajectories can a fixed GPU allocation deliver?

This procedure targets GROMACS 2025.4 with a supported CUDA or SYCL build. The [2025.4 performance guide](https://manual.gromacs.org/2025.4/user-guide/mdrun-performance.html) describes GPU-resident update and constraint calculation, including compatibility restrictions. The plan is documentation-based. No MD workload or hardware benchmark was executed for it.

## Establish the integration baseline

Prepare one production-like `.tpr` with a bounded number of steps, fixed initial coordinates and velocities, a recorded integrator, cutoff and constraint policy. Record output cadence and checkpoint policy. Choose an explicit accepted science criterion before testing, including the trajectory observables, conservation or ensemble tests appropriate to the integrator.

Inspect the installed binary and input digest from a staging allocation with one allocated GPU:

```bash
gmx --version
gmx mdrun -h
sha256sum benchmark.tpr
```

Select a case for which both update paths are supported. The first pair assumes a GPU-enabled thread-MPI binary, a single rank, four assigned physical CPU cores and a compatible PME case. Create two fresh directories, each with the same input, and run independently:

```bash
gmx mdrun -s benchmark.tpr -deffnm host_update \
  -ntmpi 1 -ntomp 4 -nb gpu -pme gpu -bonded cpu \
  -notunepme -update cpu
```

```bash
gmx mdrun -s benchmark.tpr -deffnm device_update \
  -ntmpi 1 -ntomp 4 -nb gpu -pme gpu -bonded cpu \
  -notunepme -update gpu
```

Keep GPU PME and CPU bonded calculation fixed so coordinate placement is the main change. The installed build must include GPU PME support and the input's feature combination must be compatible. Do not remove constraints or change the physics to make a candidate start. Record an unsupported configuration as rejected. Inspect startup messages because `-update auto` can select the CPU fallback when GPU update is unavailable. Use the same CPU binding for the diagnostic pair.

## Find the throughput knee within one node

Measure both configurations for one simulation using several repeats. Then consider throughput density, using the same reserved eight-core, one-GPU node envelope for every candidate below and pinning jobs to disjoint CPU subsets with the approved site launcher:

| Simultaneous independent trajectories | CPU cores per trajectory in the starting design | Compare |
| --- | ---: | --- |
| 1 | 8 | CPU and GPU update |
| 2 | 4 | CPU and GPU update |
| 4 | 2 | CPU and GPU update |

The numbers define proposed test cases. The site must support concurrent MPI or thread-MPI processes using the same allocated device. An administrator-approved sharing policy is required. Use a unique staging directory and independent approved initial state for every replica, with equivalent work per replica across candidates. Measure device memory headroom as the number increases. If scheduling does not permit shared GPU allocation, skip the concurrent cases.

The application log contains total performance and component timing. Capture wall-clock time for the complete group independently, including startup and final output. Monitor CPU placement, per-process host memory, GPU memory and transfer/activity evidence. Attribute idle host time only after checking device work and capacity pressure.

## Report accepted work and choose placement

Use the sum of accepted simulated nanoseconds divided by elapsed allocation-hours for throughput. For one shared GPU the denominator is one GPU times group wall time in hours. For runs on multiple GPUs multiply by allocated device count. Report single-trajectory time separately and include both the median and spread across repeats. Treat a failed or numerically rejected trajectory as zero completed work.

Chaotic molecular trajectories can differ when floating-point operations are reordered. Evaluate against predeclared scientific tolerances and ensembles. Keep checkpoint and restart validation separate from throughput, including a staged restart test before promoting the candidate. Do not reuse completed state in a timing comparison.

If GPU residency reduces single-trajectory latency while losing aggregate throughput at higher concurrency, preserve distinct scheduler profiles for urgent long trajectories and replica campaigns. If host integration wins when several trajectories share a GPU, capture the CPU resources that made that outcome possible. Reserve the previous tested launch profile for rollback.

**Primary sources:** [GROMACS 2025.4 performance and offload compatibility](https://manual.gromacs.org/2025.4/user-guide/mdrun-performance.html), [GROMACS 2025.4 mdrun command reference](https://manual.gromacs.org/2025.4/onlinehelp/gmx-mdrun.html).

[Related PME qualification procedure](/writing/gromacs-pme-offload-rank-gpu-qualification/).
