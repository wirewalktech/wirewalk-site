---
layout: post
title: "CP2K: qualify orbital-transformation preconditioners by converged energy and forces"
seo_title: "CP2K 2025.1 OT Preconditioner Convergence and Cost Testing"
description: "Compare CP2K orbital-transformation preconditioners for a fixed insulating-system workload, verify energy and forces, and size MPI resources by accepted calculation cost."
summary: "Separate preconditioner setup, SCF iterations and final scientific agreement before choosing an orbital-transformation profile for a larger cluster."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cp2k-ot-preconditioner-convergence-cost/
tags: [CP2K, Electronic Structure, MPI, OpenMP, SCF, Benchmarking]
content_type: How-to
domain: HPC application performance
application: CP2K
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, hardware]
---

A fast matrix multiply does not establish that a CP2K electronic-structure calculation will finish sooner or produce equivalent forces. The orbital-transformation (OT) solver changes the iterative work required to minimize the electronic energy. A costly preconditioner may reduce the number of iterations enough to justify its setup cost; equally, an inexpensive approximation may be the better choice when setup dominates at scale. Neither result can be inferred from accelerator or fabric specifications.

This runbook targets CP2K 2025.1 and the direct `FORCE_EVAL/DFT/SCF/OT` section, using the [2025.1 SCF input reference](https://manual.cp2k.org/cp2k-2025_1-branch/CP2K_INPUT/FORCE_EVAL/DFT/SCF.html) and [OT input reference](https://manual.cp2k.org/cp2k-2025_1-branch/CP2K_INPUT/FORCE_EVAL/DFT/SCF/OT.html), reviewed January 1, 2027. Do not confuse this section with the separate iterative eigensolver under `DIAGONALIZATION/OT`. The runbook is documentation-reviewed; the actual CP2K tests must be conducted on an approved staging allocation. No CP2K timing or converged electronic-structure result was measured here.

## Choose a scientifically eligible comparison

Use one representative gapped, fixed-occupation system from an accepted workflow. In particular, do not convert a metallic, spin-sensitive, or fractionally occupied model to a simple fixed-occupation insulator to fit this procedure. The 2025.1 reference includes additional OT options for occupations; their behavior is outside the scope of this narrowly controlled experiment. A difficult near-degenerate system is not a suitable first benchmark because different initial electronic states may converge to different solutions.

Start with a converged fixed-geometry energy/force input and reproduce the agreed reference on the target version. Keep all of these invariant:

- Geometry, cell, charge, spin treatment, basis and pseudopotential files, cutoff and relative cutoff.
- Functional, dispersion model, boundary conditions, k-point treatment and precision.
- SCF accuracy and stopping policy, selected energy/force observables, and initial-guess strategy.
- Compiled binary, build configuration, MPI implementation, numerical libraries, thread count and binding for the first pass.

Hash input and basis files and preserve the exact input for each run. Use private run directories and a fresh project name, or isolate copies of a validated common initial state. A cold-start profile must not accidentally inherit the previous case's wavefunction. A production warm-start profile is a separate paired experiment, especially for molecular dynamics.

## Compare preconditioner construction and application

CP2K 2025.1 documents several OT preconditioners. FULL_ALL performs a state-selective construction based on diagonalization; FULL_SINGLE_INVERSE uses a Cholesky-based inverse approximation; FULL_KINETIC uses overlap and kinetic-energy matrix information. The manual notes that FULL_ALL construction can dominate the total for large systems and that cheaper alternatives may be appropriate. These are algorithm characteristics and qualitative guidance, not performance numbers for the system being purchased.

Use fixed tolerances taken from the validated model; the following section illustrates a proposed cold-start candidate, not a complete runnable material input.

```text
&SCF
  SCF_GUESS ATOMIC
  EPS_SCF 1.0E-7
  MAX_SCF 100
  &OT T
    MINIMIZER CG
    LINESEARCH 2PNT
    PRECONDITIONER FULL_KINETIC
  &END OT
&END SCF
```

Use the explicit preconditioner name in each case, not implicitly changing defaults between builds. First compare FULL_KINETIC with FULL_ALL at a justified positive `ENERGY_GAP` that underestimates the system's HOMO-LUMO gap. The 2025.1 documentation expresses the parameter in atomic units; have the computational scientist approve a physically defensible value. Do not use the same gap uncritically for every preconditioner: the reference describes different behavior for FULL_SINGLE_INVERSE. Either retain its documented automatic choice or select a separate approved lower bound.

Only if the minimization is robust in the baseline should a second pass evaluate CG versus DIIS or other line-search choices. Changing the minimizer and preconditioner together can conceal a failed iteration policy. A timing that ends at MAX_SCF without satisfying the convergence criterion is a failed sample and must remain in the observations.

## Run a matched experiment

For an example staging allocation with four isolated assigned physical cores, use the same MPI launcher and CP2K binary for both candidates. Confirm the locally installed executable name and help before starting. If the actual site uses `srun` rather than `mpiexec`, use its supported MPI launch method consistently.

```bash
export OMP_NUM_THREADS=1
cd candidate-full-kinetic
/usr/bin/time -p mpiexec -n 4 cp2k.psmp -i case.inp -o case.out \
  > launcher.log 2> launcher.time
```

Repeat under equivalent load in independent directories and alternate order. Save exit status, final SCF convergence status, iteration count, total energy, relevant force component array and CP2K's timing breakdown. Use solver-level timing where the build exposes preconditioner-construction and application sections; routine names differ by release/build, so match the actual printed timer labels rather than hard-coding guessed names. Record requested and actual allocation, process/thread count, memory high-water mark at the job level and wall-clock seconds. Keep failed logs and note any MPI aborts.

The force comparison is made by atom identity and component in the same units, not by textual equality of the log. Establish acceptable absolute energy error, maximum force-component error, and, when appropriate, stress agreement before timing. These must be based on the scientific use case; the SCF residual alone cannot demonstrate agreement of observables across solver choices. For a geometry optimization workflow, additionally repeat the qualified optimizer trajectory or representative steps, since changed force noise can amplify the number of ionic steps.

## Rank candidates by valid-result cost

Preconditioner setup, iterative solution and postprocessing are separate cost contributions. An engineer may write the simple bookkeeping identity

```text
T_result = T_setup + T_iterations + T_remaining
allocated_core_hours = allocated_cores * T_wall_seconds / 3600
```

Do not multiply the final time per iteration by the iteration count if per-step cost varies; sum observed intervals or use the recorded aggregate. For an ensemble, include failed and retried attempts in total resource hours divided by the number of accepted scientific results. Report wall time and allocated resource cost separately; queue delay affects throughput but is not compute execution time.

Use a staged sizing grid after the numerical comparison passes: same ranks with different approved thread placement, then a few distinct MPI layouts while keeping total assigned cores explicit. A setup-dominated profile can scale differently from a multiply-dominated profile because matrix construction, orthogonalization and collectives have different communication and memory requirements. Avoid interpreting a faster four-rank case as evidence for a multi-node configuration. If no candidate reliably converges at a particular allocation, return to the last validated profile; archive the evidence rather than tightening hardware settings to hide numerical errors.

The [CP2K DBCSR GPU/NUMA qualification guide](/writing/cp2k-dbcsr-gpu-numa-binding-benchmark/) addresses a different question: whether the intended data path is available. Pair this OT admission test with that hardware-path qualification and the [scientific application collection](/applications/open-scientific-applications/). The procurement criterion is a correct, converged workload at an acceptable total resource cost—not the shortest partial SCF attempt.

Related engineering method: [CP2K forces: qualify analytical gradients with paired coordinate perturbations](/writing/cp2k-force-central-difference-qualification/).
