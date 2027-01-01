---
layout: post
title: 'VASP: benchmark k-point and band-group placement on CPU nodes'
seo_title: VASP HPC CPU Scaling with KPAR and NCORE
description: Tune VASP CPU-only KPAR and NCORE layouts with fixed electronic structure
  inputs, LOOP timings, rank mapping and scientific checks.
summary: Compare CPU-only VASP KPAR and NCORE combinations without changing the electronic
  minimization problem.
date: '2027-01-01T08:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/vasp-kpar-ncore-electronic-minimization/
tags:
- VASP
- DFT
- MPI
- CPU
- NUMA
content_type: How-to
domain: HPC application performance
application: VASP
app_family: open-scientific-applications
---

An electronic structure job with more cores is not necessarily a faster electronic structure job. For VASP, the layout of k-point groups, bands and FFT work affects how much communication crosses NUMA or node boundaries. A poor layout may consume extra memory or turn scaling into additional collective traffic.

This procedure targets CPU-only MPI runs of the VASP 6 release family. Consult the official [parallelization guide](https://vasp.at/wiki/Parallelization), [KPAR](https://vasp.at/wiki/KPAR) and [NCORE](https://vasp.at/wiki/NCORE) references for the installed point release. The GPU or OpenMP path resets NCORE to one, so do not transfer these CPU configurations to a threaded or accelerator build. No licensed VASP run has been executed here.

## Prepare one unchanged scientific test

Use a licensed installation and redistribution-approved inputs. Select a representative conventional self-consistent ground-state problem with enough irreducible k-points to exercise k-point parallelism. Avoid a multi-image or special-response calculation for this first experiment; those add further grouping constraints. Fix POSCAR, KPOINTS, POTCAR, exchange-correlation settings, cutoff, convergence tolerance, spin and the algorithm. Choose a common NBANDS that is valid for every candidate and verify the actual count in the output because VASP can adjust the count to suit rank geometry.

Create a clean scratch directory per trial. Keep original input files immutable and control whether a restart WAVECAR or CHGCAR is used; compare equivalent starting states. Confirm that the filesystem has adequate capacity and that every case runs under the same core and memory reservation. Do not expose proprietary input data in published benchmark reports.

## Select feasible groups

For a 16-rank single-node trial with four irreducible k-points, compare these layouts as candidates, not proven best settings.

| Candidate | KPAR | NCORE | Ranks per k-point group |
|---|---:|---:|---:|
| A | 1 | 1 | 16 |
| B | 1 | 4 | 16 |
| C | 2 | 4 | 8 |
| D | 4 | 2 | 4 |

KPAR must divide total ranks; NCORE must divide the ranks available to the band groups. If the actual k-point count or node topology differs, recalculate. Avoid NPAR in the same INCAR, since its legacy precedence can obscure which control is active. Set a single OpenMP thread for the CPU-only cases. Bind ranks in the site's approved placement policy, with contiguous ranks on each node as assumed by VASP's grouping scheme.

```bash
export OMP_NUM_THREADS=1
mpiexec -n 16 vasp_std > vasp.log
```

The command is run independently in each prepared case directory; it assumes a compatible approved MPI launcher and `vasp_std` on the path. Do not use it to bypass managed allocations or launch an unapproved executable.

## Compare timing only with scientific acceptance

Extract the actual parallelization header, electronic iteration count, convergence status and the LOOP and LOOP+ timing records in OUTCAR. The [official optimization notes](https://vasp.at/wiki/Optimizing_the_parallelization) explain how these timing records separate portions of the calculation. Do not compare only an unusually short electronic iteration; preserve elapsed time for the complete accepted run, the distribution of loop times and peak resident memory.

Check that every case converges to the intended state under the same numerical criteria. Compare final energies, forces, magnetic quantities and any observable that governs the scientific decision, using project-specific tolerances. Parallel reductions may alter low-order floating-point bits. If an energy, force or state changes materially, stop the performance comparison and establish the numerical cause.

## Choose a topology-sensitive default

If KPAR reduces time at fixed core count but requires more memory than the node can offer, a lower group count is often the better operational default. If one node can keep the band FFT group local while a multi-node launch splits each group across the interconnect, measure the actual placement and compare the alternative layout before attributing slowdown to link speed.

Use [NUMA first-touch testing](/writing/test-hpc-solver-numa-first-touch-memory-placement/) for CPU memory experiments and [the MPI placement guide](/writing/benchmark-mpi-placement-before-buying-more-cores/) for larger node counts. Record the last accepted INCAR and launch configuration and revert to them if convergence, capacity or cost regressions appear.
