---
layout: post
title: "GROMACS checkpoint restart: qualify append safety and recovery time"
seo_title: "GROMACS 2025.4 Checkpoint Restart and Append Safety Testing"
description: "Test GROMACS checkpoint continuity, checksum-protected output append, segmented recovery, and scheduler wall-time margins before commissioning MD capacity."
summary: "Validate continuation without missing or duplicated trajectory frames, measure checkpoint overhead, and prove the scheduler leaves time to stop."
date: "2027-01-01T10:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/gromacs-checkpoint-append-restart-qualification/
tags: [GROMACS, Molecular Dynamics, Checkpoints, Storage, Slurm, Reproducibility]
content_type: How-to
domain: HPC application performance
application: GROMACS
app_family: open-scientific-applications
---

A molecular dynamics cluster can deliver excellent integration throughput and still lose valuable work at the end of every allocation. A complete checkpoint is necessary, but a continuous trajectory with a defensible time axis is the result that a research team actually needs. Qualification therefore needs a successful continuation, a negative test for unsafe appending, and an estimate of the useful work lost around the batch-job boundary.

This procedure targets GROMACS 2025.4. The official [managing long simulations guide](https://manual.gromacs.org/2025.4/user-guide/managing-simulations.html) and [mdrun command reference](https://manual.gromacs.org/2025.4/onlinehelp/gmx-mdrun.html) were checked on January 1, 2027. The following workload procedure is documentation-based; GROMACS and the storage/scheduler combination were not executed or benchmarked here.

## Establish a reference before interrupting a run

Use a short, validated MD system using PME electrostatics with a finite step count in a version-matched `.tpr`; select sufficient steps so the split case can actually stop before the target is reached. Use the same `.tpr`, build, CPU/GPU assignment, integrator, precision, random state and output cadence for every case. Store the hash and version independently of mutable simulation output.

Reserve staging resources with a fixed CPU and accelerator allocation. For the commands below, assume a thread-MPI GROMACS binary, four assigned physical CPU cores and no device requirement. For a GPU-capable or external MPI build, substitute an already qualified launch profile consistently across cases. Create directories on approved test scratch, not inside a live run.

```bash
gmx --version
gmx mdrun -h
sha256sum benchmark.tpr
mkdir baseline split
cp benchmark.tpr baseline/
cp benchmark.tpr split/
(cd baseline && gmx mdrun -s benchmark.tpr -deffnm md \
  -ntmpi 1 -ntomp 4 -nb cpu -pme cpu -update cpu)
```

The baseline must reach the planned terminal step and meet the scientific acceptance conditions. If a compatible input generates trajectory and energy output, verify both. Otherwise establish the corresponding valid output files and time series from that input.

## Stop gracefully, then prove append continuity

In the split directory, first set a bounded wall-time parameter. Here 0.05 hours is a *proposed* 180-second trial interval, not a measured checkpoint interval or an SLA. GROMACS 2025.4 evaluates the threshold at 0.99 times the requested interval on a neighbor-search step; the allocated time must exceed that threshold and leave margin for final writes. If the run ends normally before the threshold, choose a longer test input or a shorter permitted interval and regenerate the baseline with that input.

```bash
cd split
gmx mdrun -s benchmark.tpr -deffnm md -ntmpi 1 -ntomp 4 \
  -nb cpu -pme cpu -update cpu -cpt 1 -maxh 0.05

test -s md.cpt || { echo "checkpoint missing"; exit 1; }
gmx dump -cp md.cpt > checkpoint.inspect
sha256sum md.cpt
cd ..
```

Inspect the log and checkpoint metadata to confirm the job stopped mid-simulation; do not infer a usable restart from the existence of the checkpoint. With the process fully stopped, copy the whole split directory twice to fresh scratch (ensure adequate quota).

```bash
cp -a split append-trial
cp -a split damaged-trial
cd append-trial
test -s md.cpt || exit 1
gmx mdrun -s benchmark.tpr -deffnm md -cpi md.cpt \
  -ntmpi 1 -ntomp 4 -nb cpu -pme cpu -update cpu
cd ..
```

The `-cpi` input is the saved checkpoint; *absence* of that file can instead initiate a fresh calculation, which is why the existence precheck is important. In the ordinary append branch preserve all output filenames and the same `-deffnm` setting. The checkpoint contains output identity checks. A mixture of matching and missing or altered output files should be rejected rather than silently combined.

For a negative test on the disposable damaged copy (never the accepted archive), remove one expected output from the active name by renaming it. This example assumes the original run generated both a log and energy file:

```bash
cd damaged-trial
test -s md.cpt && test -s md.log && test -s md.edr || exit 1
mv md.edr md.edr.held
if gmx mdrun -s benchmark.tpr -deffnm md -cpi md.cpt \
    -ntmpi 1 -ntomp 4 -nb cpu -pme cpu -update cpu; then
  echo "unexpected success: investigate before accepting"
else
  echo "restart rejected: inspect the diagnostic"
fi
cd ..
```

Confirm the actual diagnostic is the expected incompatible output condition; any unrelated failure is inconclusive. Restore the held file from the unchanged scratch copy for retry, or qualify `-noappend` separately. With segmented output, preserve the part identifiers and note that the checkpoint itself is normally advanced or overwritten. Do not concatenate segments until duplicate boundary frames, gaps, units, atom order and step/time metadata have been checked. The `-noappend` path is a valid operational decision, not permission to discard a damaged output file unnoticed.

## Measure the whole recovery path

| Evidence | Decision gate |
| --- | --- |
| Checkpoint readback | Resumed step agrees with the recorded stop and completes the expected remaining steps |
| Time-series outputs | No unexplained gap, duplicate frame or inconsistent energy timestamp relative to the declared output schedule |
| Domain validation | Conservation or ensemble observable meets the prespecified numerical tolerance; exact trajectory agreement is not assumed across changed configuration |
| Recovery | Checkpoint creation, durable copy, reopen, initialization and first resumed step fit the site's time budget |
| Storage | No exhausted quota, unverified scratch persistence, or overlapping writers |

Capture wall-clock durations and allocated GPU/core-hours for the complete path. Repeat split runs under representative *approved, isolated* concurrent I/O; record filesystem conditions and checkpoint sizes. Report the worst observed and distribution of stop/reopen durations, not a guarantee that a future near-deadline write will finish. Add a conservative site-defined safety margin before the scheduler's actual hard limit and rerun the test after changing the node, filesystem, driver or checkpoint policy.

Archive the pre-change tested submission profile and original immutable reference. If recovery is rejected, stop promotion, restore a verified checkpoint/output set, and treat lost or unverifiable work as incomplete. Cross-check placement with the [GROMACS GPU-resident update guide](/writing/gromacs-gpu-resident-update-ensemble-sizing/) and scheduler policy with the [Slurm checkpoint/requeue contract](/writing/slurm-checkpoint-signals-requeue-contract/). Browse related [scientific simulation procedures](/applications/open-scientific-applications/).

Related engineering method: [GROMACS RDF: qualify normalization before merging trajectory shards](/writing/gromacs-rdf-shard-normalization-qualification/).
