---
layout: post
title: "Tune Quantum ESPRESSO MPI pools, FFT tasks and diagonalization"
seo_title: "Quantum ESPRESSO 7.5: K-Point Pools, FFTs and MPI Scaling"
description: "An MPI tuning method for Quantum ESPRESSO pw.x based on k-point counts, FFT-grid dimensions, diagonalization groups and scientific convergence."
summary: "Use actual electronic-structure workload dimensions to build a parallelization matrix and compare accepted SCF calculations per allocated core-hour."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/quantum-espresso-mpi-pools-fft-diagonalization/
tags: [Quantum ESPRESSO, DFT, MPI, FFT, ScaLAPACK, Electronic Structure, HPC]
content_type: How-to
domain: HPC application performance
application: Quantum ESPRESSO
app_family: open-scientific-applications
---

An electronic-structure workload can have plenty of total computation but very little of it available to a given MPI decomposition. For Quantum ESPRESSO, the number of k-points, Fourier-grid dimensions and wavefunctions constrain useful parallel layouts. Benchmark the distribution strategy before recommending wider nodes or a faster fabric.

This procedure uses the v7.5 PWscf user guide and Quantum ESPRESSO [parallelization reference](https://quantum-espresso.org/Doc/user_guide/node20.html). It is a prospective staging experiment. No pw.x run or hardware benchmark was executed.

## Establish the calculation shape

Select a small fixed-ion self-consistent-field calculation that reflects one production workload class. Freeze crystal structure, pseudopotential files, k-point mesh, functional, cutoffs, number of bands, occupation/smearing, convergence thresholds and starting state. Fix scratch layout and file-output policy; each independent run gets a unique scratch path and fresh input state. Retain software release, executable/build switches, MPI and FFT library versions, ScaLAPACK or ELPA availability, and hardware inventory.

Run a small known-good calculation first. From its output, obtain the number of actual k-points after the calculation's symmetry treatment, the FFT-grid dimensions and the number of electronic states. A Gamma-only workload is a separate class. The number of requested mesh points is not necessarily the number distributed at runtime.

For a CPU test, reserve physical cores, fix frequency and memory allocation policy as site practice allows and hold OpenMP threads at one initially. Explicitly configure numerical-library thread counts as appropriate for the installed backend. Compare candidates with the same MPI rank count and affinity.

## Build a legal parallelization sweep

Quantum ESPRESSO divides MPI processes into different communicators. Pools distribute k-point work; FFT task groups redistribute work over wavefunctions; diagonalization groups have a square process grid. Not every calculation supports every level.

For a single-image SCF case using 32 MPI ranks, with a k-point count divisible by four, sufficient FFT planes and states, and a supported parallel diagonalization library, consider the following candidate matrix:

| Candidate | Pools | Ranks in each pool | FFT task groups | Diagonalization group |
| --- | ---: | ---: | ---: | ---: |
| A | 1 | 32 | 1 | 1 |
| B | 2 | 16 | 1 | 1 |
| C | 4 | 8 | 1 | 1 |
| D | 4 | 8 | 2 | 1 |
| E | 4 | 8 | 1 | 4 |

Run independently in separate work directories containing the same approved input file and private relative scratch paths. Use the site's compatible MPI launcher. These are two launches from the candidate matrix:

```bash
export OMP_NUM_THREADS=1
mpirun -np 32 pw.x -nk 1 -nt 1 -nb 1 -nd 1 -in scf.in > pw.log
```

```bash
export OMP_NUM_THREADS=1
mpirun -np 32 pw.x -nk 4 -nt 1 -nb 1 -nd 1 -in scf.in > pw.log
```

Change `-nt` for D, then restore it and set `-nd` for E. Check that actual group sizes and FFT decomposition match the requested values. Select fewer pools when k-point counts are small; a higher value cannot create more independent k-point work. Diagonalization and FFT grouping should respect the local PW-group size and problem dimensions. Separately preserve the automatic layout as an incumbent baseline.

For hybrid functionals or sufficiently expensive orbital calculations, the guide also documents band-group parallelization through `-nb`. That deserves a new sweep after confirming implementation support in the installed build. Do not change functional to justify a band-group experiment.

## Read the timing tree and scientific output

Check that SCF converged using the same approved residual threshold. Compare energies, forces, stresses and other calculated observables against tolerances selected by the scientific owner. Include initialization, scratch I/O and elapsed time to the accepted final result. Record the number of SCF iterations because a faster iteration can conceal more iterations.

The [timing guide](https://www.quantum-espresso.org/Doc/pw_user_guide/node19.html) explains major phases including FFT, diagonalization and communication. Use the actual output to determine whether the change reduced the dominant phase or shifted the bottleneck. Record peak memory at job and per-rank levels, with the measurement scope disclosed. A layout whose replicated data exceeds the usual memory allocation is not ready for production.

Compare median time to solution across repeat runs, strong-scaling efficiency relative to a known-good resource baseline, and reserved core-hours per accepted calculation. If the best fixed-size layout still spends time in tightly coupled communications, compare node placement and network only after validating the workload and rank mapping. Preserve the tested input and previous launch parameters for rollback.

**Primary sources:** [PWscf v7.5 user guide](https://www.quantum-espresso.org/Doc/pw_user_guide/), [parallelization levels](https://quantum-espresso.org/Doc/user_guide/node20.html), [PWscf timing guide](https://www.quantum-espresso.org/Doc/pw_user_guide/node19.html).

Related engineering method: [Quantum ESPRESSO DOS: qualify energy units and weighted spectral integration](/writing/quantum-espresso-dos-integration-unit-qualification/).
