---
layout: post
title: "Qualify LAMMPS KOKKOS rank, thread and precision choices"
seo_title: "LAMMPS KOKKOS: MPI, OpenMP, GPU and Precision Benchmark"
description: "A controlled LAMMPS KOKKOS plan for CPU MPI/OpenMP balance, GPU neighbor policy and mixed-precision scientific validation."
summary: "Separate host process layout, device neighbor-list strategy and build precision to identify supported configurations for each molecular dynamics workload."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/lammps-kokkos-rank-thread-precision-qualification/
tags: [LAMMPS, KOKKOS, Molecular Dynamics, MPI, OpenMP, GPU, HPC]
content_type: How-to
domain: HPC application performance
application: LAMMPS
app_family: open-scientific-applications
---

KOKKOS in LAMMPS can execute selected simulation styles on different hardware backends. It has a different data residency model and runtime options from the classic LAMMPS GPU package. Benchmark the KOKKOS implementation directly: a favorable result with the GPU package does not establish how KOKKOS will perform.

The reference release is LAMMPS stable 30 September 2026 update 2, using its [KOKKOS performance guide](https://docs.lammps.org/stable/Speed_kokkos.html) and [build options](https://docs.lammps.org/stable/Build_extras.html). This is a documented test plan, without measured performance results.

## Inventory the eligible styles and builds

Select a representative approved case and preserve its complete input tree, starting state, force field, neighbor cutoffs, integrator, precision requirements, seeds, output cadence and target run interval. Inventory the intended pair, bond, angle, fix, compute and long-range styles. A host-only operation may require transfers even while the rest of the calculation uses an accelerator. Use the suffix mechanism to choose supported accelerated variants. Check actual selected styles and initialization in the run logs, with explicit documentation for any remaining host work.

Inspect each independent executable:

```bash
lmp_kk_cpu -h
lmp_kk_gpu -h
sha256sum in.bench initial.data
```

The executable names are placeholders for installed modules. Record each build's accelerator backend, compiler, MPI library, bundled Kokkos version and hardware target. Capture full checksums for all required inputs as well as the two illustrated files.

## Compare CPU layouts first

Use the OpenMP-capable KOKKOS CPU build. Reserve 16 physical cores on a single staging node. Test with the site-approved MPI launcher and binding so each rank has dedicated cores, with OpenMP workers confined to the intended NUMA domain. The following two commands illustrate equal-sized allocations, in separate directories with identical input:

```bash
mpirun -np 16 lmp_kk_cpu -k on t 1 -sf kk -in in.bench -log run.log
```

```bash
mpirun -np 4 lmp_kk_cpu -k on t 4 -sf kk -in in.bench -log run.log
```

Configure rank-specific CPU binding through the installed launcher. Set `OMP_PLACES=cores` and `OMP_PROC_BIND=close` for the OpenMP test where the site validates those settings. Record observed rather than intended process affinities. Compare elapsed time, MPI exchange and memory use. If the hybrid layout crosses NUMA boundaries, repeat with confinement before interpreting differences as algorithmic.

## Compare device neighbor policies

With a compatible KOKKOS CUDA or HIP build, reserve two GPUs and start with one rank per GPU. Verify site GPU mapping and use a compatible GPU-aware MPI stack. The GPU-aware path can be disabled using `-pk kokkos gpu/aware off` if the library and release require it. Hold that choice constant across the comparison.

For a simple short-range pairwise workload supporting both policies, compare an explicit full-list, Newton-off candidate against half-list, Newton-on. Use fresh staging directories:

```bash
mpirun -np 2 lmp_kk_gpu -k on g 2 -sf kk \
  -pk kokkos neigh full newton off -in in.bench -log run.log
```

```bash
mpirun -np 2 lmp_kk_gpu -k on g 2 -sf kk \
  -pk kokkos neigh half newton on -in in.bench -log run.log
```

These policies alter the amount of force computation and exchange. They are not interchangeable for every model or style. Verify the effective startup configuration, including any input-script overrides. Preserve rejection diagnostics instead of forcing an unsupported style. Record performance from a normal run. A diagnostic CUDA run with launch blocking can aid timing attribution but cannot serve as the normal-performance baseline.

## Qualify precision as a separately compiled option

For supported releases the CMake variable `KOKKOS_PREC` accepts `double`, `mixed` and `single`. Compare two independently validated double and mixed binaries with the chosen layout fixed. Keep the remainder of the compilation recipe identical. Mixed precision retains double-precision accumulations for force, energy and virial but uses lower precision in other calculations.

Check the initial forces, relevant energies and virial with the workload owner's tolerances, then apply an agreed longer validation including energy conservation for a suitable ensemble or distributions appropriate to a thermostatted run. A short stable run alone cannot establish precision suitability. Repeat on workloads with different force-field and density characteristics before broadening the approved scope.

Report accepted simulated time per wall hour and allocated device-hours, error diagnostics, peak memory, and the exact build manifest. Keep double-precision and prior binding settings readily usable as rollback options. Promote the lowest-cost configuration that passes the defined accuracy and service goals.

**Primary sources:** [LAMMPS stable KOKKOS runtime guidance](https://docs.lammps.org/stable/Speed_kokkos.html), [KOKKOS extra build options and precision](https://docs.lammps.org/stable/Build_extras.html).

[Related classic GPU-package benchmark](/writing/lammps-gpu-package-rank-sharing-workload-benchmark/).
