---
layout: post
title: "Benchmark LAMMPS GPU rank sharing, not only one rank per GPU"
seo_title: "LAMMPS HPC GPU Package: MPI Rank Sharing and CPU Balance"
description: "A reproducible LAMMPS GPU-package acceptance plan for short-range pair calculations, host/device transfers and CPU-side work under matched resource allocations."
summary: "Test the number of MPI ranks sharing each accelerator with the actual LAMMPS force field and scientific acceptance criteria."
date: "2026-12-26T12:03:00-05:00"
category: Scientific Computing
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/lammps-gpu-package-rank-sharing-workload-benchmark/
tags: [LAMMPS, Molecular Dynamics, GPU, MPI, HPC, Benchmarking]
content_type: Technical guide
domain: Scientific applications
application: LAMMPS
app_family: open-scientific-applications
---

An accelerator can be underfed by one small molecular simulation rank, even though its memory and compute capacity are nominally sufficient. Alternatively, increasing the number of ranks sharing the accelerator can add costly transfers, CPU contention and MPI communications. LAMMPS has several acceleration packages with materially different runtime models, so the number of GPUs alone is not an adequate performance specification.

This guide deliberately focuses on the classic **GPU package**, not KOKKOS accelerated styles. The [LAMMPS stable documentation](https://docs.lammps.org/stable/Speed_gpu.html), identified as 30 September 2026 update 2 at review on December 26, describes mapping multiple MPI tasks onto each GPU; that package does not assign more than one GPU to a single MPI task. It supports acceleration for certain pair styles and selected PPPM operations. Atom coordinates and forces move between host and device during the time step, and supported PPPM acceleration still leaves the FFT on the CPU. These details motivate a rank-sharing experiment, not a claim that this implementation is universally better or worse than another.

## 1. Choose a case that represents the buyer's science

Select an authorized, bounded input with an actual force field, atom count, neighbor-list settings and boundary conditions matching the intended workload class. A pair-only teaching input does not establish throughput for a long-range electrostatics workload or one with expensive many-body calculations. Freeze the exact starting structure or checkpoint, force-field parameters, precision and simulation interval, thermostat and integration settings, random seed controls where applicable, and output cadence.

Collect the executable, launch environment and compiled styles:

```bash
lmp -h
sha256sum in.bench initial.data
```

Use the installed executable name and record checksums for all input files, not merely the two names above. The documented `-h` option identifies package and style availability. A GPU-package executable with an accelerated style does not guarantee that your case selects it, and some styles may remain CPU-side. Verify the applicable styles and startup diagnostics, including GPU backend and precision.

## 2. Keep the allocated envelope constant

Reserve an approved staging node with one exclusively allocated GPU and enough physical CPU cores for the candidate rank layouts. Let the administrator's validated MPI launch method enforce CPU binding and permit the intended ranks to see the same allocated GPU; do not expose another user's GPU or disable device isolation. Keep the total allocation resources, time window, driver, executable and launch options constant.

The [GPU package guide](https://docs.lammps.org/stable/Speed_gpu.html) documents the suffix mechanism and `-pk gpu N` selection of the number of GPUs per node. A suffix adds the GPU variant where a matching style exists. It does not turn arbitrary unsupported styles into accelerated ones.

In separate writable test directories with identical bounded inputs, compare:

```bash
mpirun -np 1 lmp -sf gpu -pk gpu 1 -in in.bench -log log.rank1
```

```bash
mpirun -np 4 lmp -sf gpu -pk gpu 1 -in in.bench -log log.rank4
```

These are documentation-supported candidate commands for a validated one-node MPI environment. In Slurm, use the site's MPI integration and verify `mpirun` sees only the allocation; alternatively use its supported `srun` mode. Explicitly bind ranks to eligible distinct cores when required by the site's launcher. Keep OpenMP settings controlled and record them. Do not use rank oversubscription or CPU affinity changes as an uncontrolled shortcut.

If the four-rank candidate cannot fit the reserved cores or accelerator memory, stop and record that failure. Use separate directories so trajectory and restart outputs cannot overwrite one another. The first accepted run establishes a baseline for that input, not necessarily the fastest possible layout.

## 3. Read component timing and scientific validity

Record the completed number of time steps and elapsed phase time, along with LAMMPS's end-of-run timing and throughput output. Capture GPU initialization messages and actual device assignment, CPU affinity, memory pressure, and any observable GPU or host-device activity using approved tools. A higher GPU utilization percentage is not proof of correct or useful computation.

| If the additional ranks... | Investigate |
| --- | --- |
| Increase pair throughput but not overall throughput | Host-side integration, reductions, long-range solver, neighbor work, output or MPI overhead may become limiting. |
| Increase memory pressure or fail to start | Multiple ranks can duplicate or enlarge storage requirements on the device; validate the actual footprint. |
| Degrade pair throughput and add rank waiting | Smaller subdomains or contention may outweigh the benefit of additional concurrent work. |
| Produce different scientific observables | Verify force-field implementation, precision and input; reject if outside the science owner's accepted tolerance. |

Some scientific trajectories are chaotic and sensitive to reduction order; use a predefined ensemble or physical-observable test where appropriate. Raw output file equality is not a substitute for validation. Use the same number of completed steps and input semantics for every comparable timing; retain rejected runs and their failure reasons.

## 4. Make the procurement question explicit

An improvement for a single long trajectory at four ranks per GPU may be undesirable when the operational workload comprises thousands of independent short simulations. Run a second controlled campaign that measures accepted simulations per node-hour in a representative mix of case sizes. Report both the single-case time to solution and cluster-oriented throughput. If you later compare KOKKOS or another acceleration path, keep it a separately qualified application build with its own compatibility and numerical checks, rather than silently swapping packages under one benchmark label.

Promote the least-cost layout that passes the intended scientific and service goals. Retain old input manifests, executable versions and launch settings to allow rollback without changing the force field or precision assumptions. No physical benchmark is asserted by this article.

**Sources:** [LAMMPS stable GPU package](https://docs.lammps.org/stable/Speed_gpu.html), [stable command-line options](https://docs.lammps.org/stable/Run_options.html), [stable package command](https://docs.lammps.org/stable/package.html).

[More in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).
