---
layout: post
title: "NAMD: qualify pairlist regeneration against energy conservation and memory cost"
seo_title: "NAMD 3.0.1 Pairlist Distance, Regeneration and Energy Drift Testing"
description: "Test NAMD pairlist distance and regeneration cadence using controlled energy logs, invalidation counts, elapsed time and memory demand before scaling molecular dynamics."
summary: "Separate nonbonded pairlist rebuild cost from physical accuracy, and reject configurations that improve throughput by changing the modeled interactions."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/namd-pairlist-regeneration-energy-qualification/
tags: [NAMD, Molecular Dynamics, Memory, CPU, Benchmarking]
content_type: How-to
domain: HPC application performance
application: NAMD
app_family: open-scientific-applications
reference_topics: [applications, hardware, benchmarking, parallel-programming]
---

The nonbonded pairlist is a useful place to investigate NAMD performance because candidate interactions are reused instead of searching for nearby atoms every integration step. Enlarging the candidate radius or rebuilding lists more frequently can trade memory and computation for fewer invalidations. Neither behavior establishes that the physical model has remained intact. An apparent throughput increase obtained by changing the interaction cutoff or by silently switching force-field options is not a successful optimization.

This guide targets NAMD 3.0.1 and the [non-bonded interaction distance](https://www.ks.uiuc.edu/Research/namd/3.0.1/ug/node89.html) and [configuration parameter](https://www.ks.uiuc.edu/Research/namd/3.0.1/ug/node12.html) chapters. The [complete manual](https://www.ks.uiuc.edu/Research/namd/3.0.1/ug.pdf), particularly the nonbonded-distance and energy-output discussions, is the supplementary source. Reviewed January 1, 2027. No NAMD binary or cluster was available for execution; the small synthetic energy-series fixture below tests data handling, not the molecular dynamics engine.

## Separate the physical cutoff from the candidate list

For this experiment select an existing accepted configuration with nonbonded switching enabled. Keep cutoff, switching distance, long-range solver settings, force-field data, timestep, integration settings and numerical precision fixed. The NAMD 3.0.1 manual describes `pairlistdist` as a distance at least as large as the cutoff, in angstroms; the candidate list can therefore contain pairs outside the instantaneous interaction cutoff.

The buffer is not an extension of the modeled potential. A pair originally outside the cutoff might approach during the integration steps before a rebuild. A larger buffer allows that pair to be considered without changing the physical cutoff. The implementation checks list validity; according to the manual, an excessive displacement invalidates affected lists and temporary lists handle the interactions. These events may waste computation even though the interactions are still evaluated. Use `outputPairlists` in a diagnostic pass to obtain periodic warning summaries. Do not equate an invalidation warning with proven wrong forces.

The tuning mechanism is build- and workload-specific. Start on the CPU multicore path, not with an assumption that the GPU-resident implementation has identical pairlist internals or honors every tuning parameter identically. A later GPU experiment is a separate acceptance family, with the documented feature scope for that build.

## Build the comparison matrix

Clone the validated configuration into isolated scratch directories. Preserve restart coordinates, velocities, cell state and input file hashes. Have the scientific owner define a stable short constant-energy validation case (NVE, no thermostat/barostat or other active energy-changing algorithm) and separately retain the real production ensemble. A suitable system may be an equilibrated fixed-cell solvated molecule for which the owner has accepted an integration timestep. Do not turn off temperature or pressure control in a live job to construct this test.

On the CPU path, the manual documents `pairlistsPerCycle` as the number of list generations per cycle. The proposed settings below illustrate relative changes only; take the first distance and cadence from the accepted configuration and verify that each candidate is valid for its `stepspercycle`. If the accepted physical cutoff is not 12 angstroms, these literal distances are not appropriate.

| Candidate for a 12 Å cutoff | pairlistdist (Å) | pairlistsPerCycle | Question |
|---|---:|---:|---|
| Baseline example | 13.5 | 2 | Existing accepted buffer and cadence |
| Wider buffer | 14.5 | 2 | Does avoiding invalidations offset more candidates? |
| More frequent builds | 13.5 | 4 | Does earlier regeneration improve useful work? |
| Combined | 14.5 | 4 | Is extra maintenance now redundant? |

The candidate table assumes a suitable multiple of the cadence in the established cycle. Do not change `stepspercycle` or other timing relationships casually; multiple-time-step integration and energy checks must remain aligned. The first pass is one variable at a time. Remove candidates that violate configuration checks, exceed the allocation, or differ from the accepted force model.

The minimal patch for the wider-buffer diagnostic is:

```text
pairlistdist 14.5
pairlistsPerCycle 2
outputPairlists 100
```

The values are proposed, not measurements or defaults to recommend to every reader. Set them before the first run command in a dedicated configuration copy, replacing any earlier definitions. Use the same energy output cadence and warning output across all candidates in the diagnostic stage. Preserve logging cadence in subsequent comparisons because energy calculations, reductions and output can themselves affect throughput.

## Run safely and capture actual costs

For a local multicore NAMD 3.0.1 binary, the [platform launch instructions](https://www.ks.uiuc.edu/Research/namd/3.0.1/ug/node93.html) document the `+p` thread count. The following command assumes an authorized eight-core allocation and a scratch-only prepared configuration; choose an explicit resource count appropriate to the allocation.

```bash
set -e
cd wider-buffer
/usr/bin/time -v namd3 +p8 probe.conf > run.log 2> run.time
grep '^ETITLE:' run.log | head -1
grep '^ENERGY:' run.log | tail -3
```

Do not paste a multicore command into a network-enabled Charm++ build without adapting the site-approved launch method. For rank-scaling use the appropriate MPI or native network launcher; record process and thread placement from the allocation. Keep the baseline single-node CPU experiment repeatable first.

Capture exit status, elapsed wall time, NAMD's own timing records, pairlist warning summaries, number of completed steps, and resident memory from job accounting. A GNU time maximum-resident-set value is scoped to its measurement semantics, not a sum of all MPI ranks; use node or cgroup aggregation for multi-process budget decisions. Do not interpret a missing warning as zero warnings if logging was disabled or truncated.

## Test energy drift and scientific agreement

Use the `ETITLE:` row to map the energy column labels; avoid assuming that a particular whitespace index always means total energy. The manual describes `TOTAL` and, for ordinary constant-energy mode, the related smoother `TOTAL3`; GPU-resident mode uses a different moving average field `TOTALAVG`, not a universally interchangeable conserved observable. For this CPU test choose the agreed constant-energy observable with the domain scientist and retain units. State the time window and fit the trend after the excluded warmup. Compare the slope and fluctuation range, not just the first and last sample. Confirm the same preprocessing, energy cadence, time origin and time unit for both series. A transient can dominate an endpoint difference.

This original Python fixture tests the slope calculation on explicitly synthetic numbers. In the operational analysis use parsed, finite actual observations, physical time in picoseconds and the fixed validated energy units. The synthetic labels below are not NAMD output.

```python
def drift(samples):
    if len(samples) < 3:
        raise ValueError("too few observations")
    tbar = sum(t for t, _ in samples) / len(samples)
    ebar = sum(e for _, e in samples) / len(samples)
    sxx = sum((t - tbar)**2 for t, _ in samples)
    if sxx == 0:
        raise ValueError("identical times")
    return sum((t - tbar)*(e - ebar)
               for t, e in samples) / sxx

assert drift([(0, -50), (1, -49), (2, -48)]) == 1.0
assert drift([(0, -50), (1, -50), (2, -50)]) == 0.0
print("synthetic slopes: 1.0, 0.0")
```

Do not use this small script as a statistical confidence estimator: correlated fluctuations require block-aware analysis and uncertainty estimates. Before using real logs require monotonically increasing times, finite values and complete NAMD outputs, then compare against tolerance agreed for the specific test size, timestep and force model. Chaotic trajectories need appropriate statistical agreement rather than coordinate identity at long times. Use independently selected structural/thermodynamic observables, an accepted equilibrium reference, and repeat measurements. The production-ensemble test must verify the quantities the actual workflow reports, not simply reuse the constant-energy threshold for a thermostatted case.

## Interpret and admit

Calculate wall seconds per completed and scientifically accepted step. Hold any profile that produces a configuration error, memory exhaustion, materially changed scientific observables or unexplained drift; it is not eligible for throughput ranking. If warning reductions accompany a larger memory footprint with no improvement to elapsed time, retain the smaller baseline. If more frequent builds reduce transient invalidations but decrease overall throughput, choose the baseline cadence. If elapsed time improves with unchanged observables and lower median as well as slow-tail durations, repeat on representative system sizes and hardware shapes. The best single-node profile is not necessarily the best distributed-memory profile because migration, decomposition and load balance change.

Archive exact NAMD input settings, software and hardware identity, baseline and candidate runs, energy evidence and acceptance rationale. Rollback means removing the candidate configuration from the staging runbook and restarting with the accepted configuration from a preserved valid state; do not continue a scientifically rejected trajectory as if it were valid. This qualification complements Wirewalk's [NAMD GPU-resident topology guide](/writing/namd3-resident-peer-topology-molecular-dynamics/) and the [HPC Applications hub](/applications/).
