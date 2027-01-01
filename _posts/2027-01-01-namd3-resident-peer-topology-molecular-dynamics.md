---
layout: post
title: 'NAMD 3 GPU-resident simulations: qualify peer topology before scaling'
seo_title: NAMD 3 GPU Resident Mode and Peer Access Qualification
description: Compare single-GPU and tightly coupled multi-GPU NAMD 3 resident-mode
  simulations with fixed molecular inputs and validated scientific observables.
summary: Check intra-node GPU accessibility and accepted simulation progress before
  adding GPUs to NAMD.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/namd3-resident-peer-topology-molecular-dynamics/
tags:
- NAMD
- Molecular Dynamics
- GPU
- NVLink
- Benchmarking
content_type: How-to
domain: HPC application performance
application: NAMD
app_family: open-scientific-applications
---

NAMD 3 offers GPU-resident execution, which changes where integration occurs and how molecular simulation state is held between time steps. It also changes the placement question: a second device in the same node need not improve an individual trajectory if the simulation's work granularity or peer connectivity is unsuitable.

The [NAMD 3.0 user guide](https://www-s.ks.uiuc.edu/Research/namd/3.0/ug/node102.html) documents GPU-resident and offload modes; the [NAMD 3.0.1 resident-mode note](https://www.ks.uiuc.edu/Research/namd/3.0.1/gpu_resident.html) discusses supported tightly coupled devices. This guide addresses that release family and is a documentation-based staging plan, not a measured NAMD benchmark.

## Confirm a compatible workload and build

Start with a fixed system, ideally a small validated equilibrium segment available for benchmarking. Retain the topology, coordinates, restart velocities, periodic cell, force field, PME parameters, timestep, constraint settings, seed, thermostat/barostat settings, and energy, restart and trajectory writing intervals. Use supported features only: check the resident-mode compatibility table for the exact version, since a feature supported by offload mode is not necessarily supported in resident mode.

Confirm that the binary is actually a resident-capable CUDA or HIP build. A GPU-enabled binary alone does not establish resident support. Use a single-node multicore build for the following example, and isolate it to a scheduler allocation with the chosen GPUs and enough physical CPU cores. No sharing with another job or arbitrary visibility override.

On NVIDIA nodes, collect topology using `nvidia-smi topo -m` and identify visible device IDs; on AMD use the approved platform's GPU topology facilities. The GPU ID in the launcher refers to the runtime-visible device set, not necessarily a global chassis index. A topology chart is not a functional peer-memory test; use the supported device-to-device validation on the assigned devices before committing to a tightly coupled resident run.

## Establish a one-GPU reference

Create two distinct run directories and ensure all paths in the simulation configuration and output names refer to the intended run. Enable `GPUresident on` in the resident configuration only. With a compatible multicore binary and eight allocated CPU threads, an illustrative launcher command is:

```bash
namd3 +p8 +devices 0 test-resident.namd > resident-1gpu.log
```

For the comparable GPU-offload baseline, use the appropriate build and `GPUresident off` if the installed build supports those alternatives. Check the startup log for actual mode, feature support, devices and Charm++ processing units. Do not treat fallback to another mode as successful qualification.

## Measure an equal segment

For the second experiment, reserve two suitable peer-connected GPUs and size the CPU reservation to the selected NAMD processing units. Select a compatible processing-unit count and PME placement with the installed guide; do not assume proportional CPU thread increases are always beneficial. Record the exact launcher and device map.

Run the same count of accepted MD steps, with the same output and restart schedule. Exclude initialization from steady-state timing only if you also report total job time. Collect simulated nanoseconds per day and GPU-hours per simulated nanosecond for each accepted run. GPU utilization by itself says little about a small trajectory with insufficient work to fill multiple devices. Do not compare ensembles of independent replicas against one trajectory using a single trajectory-time denominator.

## Check the physics and adopt the resource model

A trajectory produced by floating-point parallel arithmetic need not be bit-identical step for step. Check initial forces and energies against a trusted reference; verify temperature, pressure, constraint status, restart readability, and a predefined energy-conservation or statistical observable for the chosen ensemble. Fail cases with unsupported physics changes or invalid trajectories even if runtime improves.

If two GPUs accelerate one trajectory but have worse GPU-hour efficiency, the queue should offer that layout only for justified turnaround-sensitive jobs. For small independent trajectories, test two isolated one-GPU jobs as a separate throughput experiment. Retain the original validated build and configuration for rollback. Cross-reference [GPU physical rank affinity](/writing/gpu-rank-affinity-contract/) before extending this method to other nodes, and [GROMACS GPU ensemble sizing](/writing/gromacs-gpu-resident-update-ensemble-sizing/) for a related application-specific capacity approach.
