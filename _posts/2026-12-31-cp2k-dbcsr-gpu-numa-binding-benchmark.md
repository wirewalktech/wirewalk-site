---
layout: post
title: "Qualify CP2K CPU and GPU performance with NUMA-aware MPI placement"
seo_title: "CP2K 2025.2: GPU Acceleration and MPI/OpenMP Binding"
description: "A CP2K 2025.2 test plan for DBCSR acceleration, NUMA-local MPI/OpenMP layouts, accurate CPU baselines, and verified electronic-structure results."
summary: "Compare workload-specific CP2K builds and rank-thread layouts at matching numerical settings, with resource and accuracy evidence."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cp2k-dbcsr-gpu-numa-binding-benchmark/
tags: [CP2K, DBCSR, DFT, NUMA, GPU, MPI, OpenMP, HPC]
content_type: How-to
domain: HPC application performance
application: CP2K
app_family: open-scientific-applications
---

CP2K covers calculations with very different acceleration opportunities. Electronic-structure methods can spend time in distributed sparse block multiplication, FFTs, dense eigensolvers or portions of the code that still run on CPUs. An accelerator benchmark dominated by one of these phases cannot establish the economics of every method.

The [CP2K 2025.2 build reference](https://manual.cp2k.org/cp2k-2025_2-branch/getting-started/build-from-source.html) documents CUDA and HIP accelerator build selections. The [CP2K benchmark suite](https://www.cp2k.org/performance/index.html) separates problem types and explores MPI and OpenMP layouts. The procedure below uses these sources to define a staging experiment. No CP2K or GPU runtime tests were performed for this guide.

## Freeze the workload and build inventory

Start with an approved benchmark input, for instance the CP2K suite's H2O-64 Quickstep workload. Include a larger DFT case representative of expected production scale before drawing capacity conclusions. Preserve basis sets and pseudopotentials, electronic structure method, SCF thresholds, cutoff, restart settings, initial coordinates and velocities, MD step count, and output cadence. Collect input hashes and dependent data files.

Use a validated CPU-only 2025.2 build and a GPU-enabled 2025.2 build with the same method capabilities. CP2K's DBCSR dependency implements distributed sparse block operations and supports accelerator backends. Verify that the installed DBCSR libraries were built for the intended device as well as CP2K itself. Record compiler, build manifest, DBCSR version, MPI and BLAS/ScaLAPACK libraries, CUDA/HIP runtime when applicable, and device driver.

The 2025.2 CMake switches `CP2K_USE_ACCEL` and `CP2K_WITH_GPU` identify the acceleration backend and target. They describe build configuration; they do not by themselves prove which kernels actually execute on a GPU.

## Establish a topology-aware CPU baseline

Use one staging node with 32 reserved physical CPU cores, collected across known NUMA regions. Start by identifying CPU/socket/NUMA relationships and locally visible devices:

```bash
lscpu -e=CPU,CORE,SOCKET,NODE
numactl --hardware
```

Run on the assigned cores using the site's approved launcher. Keep threads per MPI task within one NUMA region and verify actual binding. Compare multiple factorizations of the same 32 cores, such as 32x1, 16x2, 8x4 and 4x8, only when a domain has sufficient assigned cores. Ensure library worker threads do not silently introduce oversubscription.

In each fresh directory containing the same approved input, use the installed MPI/OpenMP binary:

```bash
export OMP_NUM_THREADS=4
export OMP_PLACES=cores
export OMP_PROC_BIND=close
mpirun -np 8 cp2k.psmp -i benchmark.inp -o run.out
```

Repeat with the other rank/thread products and validated launcher binding. Inspect SCF completion and final outputs before retaining timings. Measure all candidates on the same CPU model with the same core allocation.

## Compare GPU-aware builds and placement

On a GPU-capable node, retain the CPU-only build as a matched host reference. Use a consistent node and CPU entitlement, then load the verified accelerator build. For an initial two-device launch, begin with one MPI task associated with each accelerator, sufficient local CPU threads and a site-supported rank/device mapping. For more ranks per device, validate device selection and sharing policy, rank binding and memory headroom explicitly.

Keep the total 32 CPU cores constant while varying rank count only through approved combinations that remain NUMA-local. Avoid running a two-GPU test with a separate CPU architecture or faster numerical library and attributing all differences to device acceleration. Preserve both build manifests if dependencies cannot be identical. Record whether device execution actually occurred using approved profiling and device activity evidence. Compare complete SCF or MD elapsed time rather than device utilization.

## Evaluate complete scientific work

Collect the CP2K timing tree, SCF cycle counts, total wall time, peak CPU/GPU memory, failure diagnostics and output hashes. Check total electronic energy, forces and relevant accepted observables against predefined scientific tolerances. MD ensembles require method-appropriate longer checks. A case that fails SCF convergence or changes the method should not count as completed work.

For each workload class, publish the best accepted time per calculation and allocated core- and GPU-hours, the exact rank/thread/device placement and the range across repeat runs. Keep the CPU-only launch available as a rollback path when a method is unsupported or when resource economics favor host execution.

**Primary sources:** [CP2K 2025.2 build guide](https://manual.cp2k.org/cp2k-2025_2-branch/getting-started/build-from-source.html), [CP2K benchmark cases](https://www.cp2k.org/performance/index.html), [CP2K DBCSR overview](https://www.cp2k.org/dbcsr).
