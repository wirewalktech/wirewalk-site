---
layout: post
title: "Quantum ESPRESSO: test clean stops before the scheduler wall-time limit"
seo_title: "Quantum ESPRESSO 7.5 Clean Stop and Restart Wall-Time Testing"
description: "Qualify pw.x restart_mode, max_seconds, persistent scratch, and MPI layout on a stopped calculation before relying on batch-job continuation."
summary: "Make a supported clean interruption, retain the exact state and rank layout, and compare the resumed result to an uninterrupted reference."
date: "2027-01-01T10:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/quantum-espresso-clean-stop-walltime-restart/
tags: [Quantum ESPRESSO, Electronic Structure, MPI, Storage, Reproducibility, Slurm]
content_type: How-to
domain: HPC application performance
application: Quantum ESPRESSO
app_family: open-scientific-applications
---

Restart capability is a capacity requirement for large plane-wave electronic structure calculations. If allocations end in the middle of an SCF iteration or before wavefunctions are persisted, extra MPI ranks may only accelerate the next lost attempt. A restart profile must show that a clean interruption can be continued on the actual filesystem, with the saved state and the same process decomposition.

This plan targets Quantum ESPRESSO (QE) 7.5 `pw.x`, using the official [PWscf version 7.5 input reference](https://www.quantum-espresso.org/Doc/INPUT_PW.html) and [restart guide](https://www.quantum-espresso.org/Doc/pw_user_guide/node20.html), checked January 1, 2027. The commands and recovery plan are documentation-reviewed, not a measured QE run or storage benchmark.

## Bound the experiment

Select an approved SCF calculation with known converged energy, a scientifically acceptable cell/k-point configuration, and recorded pseudopotential hashes. Use a moderately sized test that takes long enough to exercise the stop path. Avoid changing the cutoffs, physics or convergence tolerances merely to make the test faster. Record the compiled program, MPI implementation, linked math libraries, OpenMP thread count, ranks, pools and local working directory. If production uses accelerated or hybrid kernels, repeat the accepted procedure on that exact validated build.

Use separate scratch trees for the uninterrupted and interrupted cases. For the latter keep a stable, persistent `outdir` visible to every rank. If it is node-local, document a separately tested relocation strategy; do not assume a subsequent allocation lands on the same node. For this trial do not set a separate `wfcdir`; otherwise inventory and preserve that path too. Keep directory ACLs private, and never let independent jobs write the same `prefix` and `outdir` simultaneously.

Within each directory, create a copy of the validated input, adapting only the test paths and stop policy. The following are fields to set in the existing control namelist, not a complete simulation input:

```fortran
&CONTROL
  calculation = 'scf',
  prefix = 'qe_gate',
  outdir = './scratch',
  restart_mode = 'from_scratch',
  disk_io = 'low',
  max_seconds = 120,
/
```

Use the same I/O policy in the baseline and split cases, choosing a policy that supports the desired continuation. For the uninterrupted reference, omit the `max_seconds` limit and reserve enough scheduler wall time to finish. Do not reduce disk activity to a mode that does not save the required continuation state. The documented `disk_io` modes differ in the residence and persistence of data, so test any switch independently.

## Initiate the clean interruption

In the staging allocation, on the split path, prepare its initially empty scratch directory and launch a fixed configuration. The commands assume four assigned physical cores and a four-rank MPI allocation using the site's approved MPI launcher with the same launcher used for baseline. One pool is explicit; keep any other parallelization choices unchanged.

```bash
mkdir -p scratch
export OMP_NUM_THREADS=1
mpiexec -n 4 pw.x -npool 1 -in stop.in > stop.out 2>&1
find scratch -maxdepth 2 -type f -printf '%s %p\n' | sort -k2
```

The 120-second value is a proposed stop trigger. The QE 7.5 input reference describes this as a CPU-time limit, so measure its relationship to scheduler wall time for your build. QE attempts to finish stopping at a safe point, then has to write state; it is not a guarantee of a 120-second wall-clock completion. If the tiny SCF job converges first, increase the representative workload or change the stop interval while keeping reference physics fixed. Examine the log: an application-controlled stop is a prerequisite, not equivalent to a wall-time kill. Do not rely on experimental signal-trapping support without verifying the build. The documented `prefix.EXIT` mechanism is an alternate explicit stop request, but it must be scoped to the test's prefix and directory.

Only after the first process exits, preserve the log and a stopped, immutable copy of the complete scratch tree. Include files outside the usual prefix directory if the build writes them there. Hash the archived files and verify the archive is readable before proceeding.

## Continue in place, not as a new calculation

Create `resume.in` as a copy of `stop.in`, with only these control changes:

- `restart_mode = 'restart'`.
- Omit the test stop limit (or choose an approved longer limit within a sufficiently long scheduler allocation).

Keep the prefix, outdir, working directory mapping, process count and parallelization identical. QE 7.5 documents this restart option specifically for cleanly interrupted calculations with the same processing configuration. It is not a generic method for initializing a different calculation or NSCF run. Do not switch rank count or pools on a pending restart merely because a different partition is free.

```bash
export OMP_NUM_THREADS=1
test -d scratch/qe_gate.save || { echo "expected data tree missing"; exit 1; }
mpiexec -n 4 pw.x -npool 1 -in resume.in > resume.out 2>&1
grep -E 'convergence has been achieved|total energy|JOB DONE' resume.out
```

The grep is a diagnostic convenience, not an acceptance test. Check the actual program exit, successful state reuse, converged terminal SCF conditions and the final values. Compare total energy in identical units, charge and magnetization where relevant, residual/convergence status, and forces or stress if the reference includes those quantities, using domain-specific tolerances selected in advance. An existing directory does not establish valid file contents, and a clean program exit alone does not establish scientific convergence.

## Commission the time and storage budget

Record time from launch to stop request, duration until process exit and verified archive, bytes persisted, restart initialization duration, and time to final converged result. Repeat at each planned parallelization profile as a *separate* baseline/restart pair. The larger profile may have a different write tail even when its per-iteration compute time improves. Test on isolated representative shared storage with approved contention, not against production job state.

Account for the batch launch, longest observed stop and write tail plus explicit reserve when setting the scheduler limit. If a run cannot consistently stop and read its state, reject that profile for time-limited work; choose longer allocation windows or verified scratch and retain the last accepted configuration. Recovery after an arbitrary process kill is not established by this test. Keep the original run and archived checkpoint unchanged until the new final result is accepted.

For MPI sizing before such a run, use the [QE pools/FFT/diagonalization guide](/writing/quantum-espresso-mpi-pools-fft-diagonalization/). Pair the recovery budget with the [Slurm checkpoint and requeue contract](/writing/slurm-checkpoint-signals-requeue-contract/) and the [scientific simulation collection](/applications/open-scientific-applications/).
