---
layout: post
title: "Abaqus/Standard restart: prove nonlinear state continuity before sizing checkpoint I/O"
seo_title: "Abaqus Standard Restart Output Frequency and State Continuity Test"
description: "Qualify Abaqus/Standard 2026 restart files, increment cadence, nonlinear material state and storage recovery before accepting a wall-time limited job."
summary: "Use a small path-dependent material reference and an uninterrupted baseline to separate restart validity, storage overhead and operational recovery."
date: "2027-01-01T11:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/abaqus-standard-restart-state-continuity/
tags: [Abaqus, Finite Elements, Restart, HPC, Checkpoint, Nonlinear Mechanics, Storage]
content_type: How-to
domain: HPC application performance
application: Abaqus/Standard
app_family: commercial-simulation
---

When a nonlinear structural solve has consumed hundreds of core-hours, a restart that opens successfully is not sufficient evidence that the state is scientifically correct. A material history variable or load history reset can change the remainder of a calculation even when the initial deformed shape looks plausible. The restart policy must survive a controlled readback, and its write overhead and staging requirements must fit the system.

This test targets Abaqus/Standard 2026, not Abaqus/Explicit or a linear perturbation procedure. The [2026 analysis guide](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEANLRefMap/simaanl-c-restart.htm), [restart output configuration](https://docs.software.vt.edu/abaqusv2026/English/SIMACAECAERefMap/simacae-t-simodbrestart.htm) and [RESTART keyword reference](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-restart.htm) describe relevant restart semantics. The vendor runtime is unavailable locally. The input decks and commands below are proposed procedures, reviewed against those references, not executed analyses or a claim of measured restart time.

## Prove a path-dependent state on a small deck

Use an authorized licensed installation and a disposable directory on approved scratch. Establish a fixed version/build, solver controls, CPU and memory settings. Start with one core so layout and parallel ordering cannot conceal a state discrepancy. The tiny input below uses consistent N-mm units: one truss of unit length and area with elastic-plastic hardening, prescribed extension, and a second step that returns displacement to zero. Plasticity creates a history dependent on the load path. This is a manufactured numerical fixture, not a validated structural design.

Save the following as `producer.inp`.

```text
*HEADING
Uniaxial restart state continuity fixture
*NODE
1, 0., 0., 0.
2, 1., 0., 0.
*ELEMENT, TYPE=T3D2, ELSET=EALL
1, 1, 2
*SOLID SECTION, ELSET=EALL, MATERIAL=MAT
1.
*MATERIAL, NAME=MAT
*ELASTIC
200000., 0.3
*PLASTIC
250., 0.
300., 0.01
*BOUNDARY
1, 1, 3
2, 2, 3
*STEP, NAME=LOAD, NLGEOM=NO
*STATIC
0.1, 1., 1.e-5, 0.1
*BOUNDARY
2, 1, 1, 0.003
*RESTART, WRITE, FREQUENCY=5
*OUTPUT, FIELD, FREQUENCY=1
*NODE OUTPUT
U, RF
*ELEMENT OUTPUT, ELSET=EALL
S, PEEQ
*END STEP
```

The second step definition is the same in both the uninterrupted run and the restart continuation. Save it as `unload.inc`.

```text
*STEP, NAME=UNLOAD, NLGEOM=NO
*STATIC
0.1, 1., 1.e-5, 0.1
*BOUNDARY
2, 1, 1, 0.
*OUTPUT, FIELD, FREQUENCY=1
*NODE OUTPUT
U, RF
*ELEMENT OUTPUT, ELSET=EALL
S, PEEQ
*END STEP
```

Create the uninterrupted baseline by concatenating the producer and continuation. Create the restart deck from the first completed step and append the same continuation. On a POSIX shell in the fresh test directory:

```bash
cat producer.inp unload.inc > baseline.inp
printf '*RESTART, READ, STEP=1\n' > resumed.inp
cat unload.inc >> resumed.inp
abaqus job=baseline input=baseline.inp cpus=1 interactive
abaqus job=producer input=producer.inp cpus=1 interactive
# Inspect producer completion status and restart file set first.
abaqus job=resumed input=resumed.inp oldjob=producer cpus=1 interactive
```

Run each command only after the preceding job has actually completed successfully. An interactive launcher exit is not the scientific success condition; inspect solver completion messages and output databases. Record the exact old-job identity, input digest and all restart file sizes; use an immutable copy for every continuation experiment. Abaqus/Standard uses restart and companion database/part/result files depending on the analysis; retain the entire required set from the same run. A readable ODB alone is not a restart package. Check staging space first: the restart reference documents a size limitation for the `.res` file.

## Compare nonlinear state, not just the final displacement

In Abaqus/CAE Visualization, inspect the LOAD endpoint in the producer output database and the same endpoint in the uninterrupted baseline. Compare displacement at node 2, reaction force, element stress and PEEQ (equivalent plastic strain). The imposed displacement is 0.003 in LOAD and zero after UNLOAD; plastic strain should be nonzero after the load, because the nominal elastic trial stress exceeds initial yield. Zero endpoint displacement alone is therefore a weak indicator of history correctness.

From the restarted and baseline UNLOAD steps, export identical node and element quantities across matching physical step times. Account for output frame availability without treating an absent sample as zero. Compare the endpoint, peak differences and any changes in loading/unloading branch; predeclare absolute and relative tolerances. Values outside tolerance, missing intervals, nonphysical plastic history or warnings about incompatible restart data are failures regardless of time saved. Save the complete logs and input definitions. A difference that only appears with multiple ranks merits a separate deterministic/repeatability investigation, not a relaxed acceptance gate by default.

## Qualify the storage and wall-time contract

Abaqus/Standard restart writing is disabled by default in many CAE-generated steps. Verify actual generated keywords, not a dialog screenshot. The standard input option `*RESTART, WRITE, FREQUENCY=N` writes restart state periodically by increment count and also at step completion. Actual increment duration can vary widely. With supported procedures, output may instead be requested at time intervals; forcing exact marks can change the number of integration increments. Treat exact marks and approximate interval choices as numerical/compute changes, not solely storage changes. The same official keyword reference describes `OVERLAY`, which retains only the latest saved increment within each step and sacrifices historical restart points.

After the small test passes, select a representative fixed production-like model in a staging allocation and compare:

| Trial | Restart policy | What must be measured |
| --- | --- | --- |
| Reference | Accepted current cadence | Correct output, elapsed duration and peak storage |
| Frequent | Smaller increment interval N | Write overhead, generation size and recoverable progress |
| Sparse | Larger N | Worst observed work between usable restart points |
| Overlay | Same cadence but latest-only within each step | Storage reduction and loss of fallback states |

Measure restart packaging/staging and time to first correctly continued increment, not just file-write wall time. Retain at least one verified earlier generation outside the active write directory if the operational policy requires fallback. Do not confuse successful completion of an end-of-step restart with survival of abrupt process or power loss. The Abaqus analysis guide warns that abrupt OS-level termination or power failure can prevent successful restart. An orderly stop in a test allocation and validated retained artifacts are necessary; production kill signals and destructive power tests are outside this procedure. Where the site scheduler imposes wall time, coordinate supported shutdown handling with HPC operations and compare the measured safety margin with actual final-file flush duration.

Accept a storage design when the recovered scientific outputs match, unique completed work per allocated core-hour meets the target, and usable restart generations fit measured storage and staging budgets. Restore the untouched input and previously accepted cadence if a candidate fails. [Abaqus/Standard solver parallel scaling](/writing/abaqus-standard-solver-parallel-scaling/) addresses a different issue, and [checkpoint tails under mixed load](/writing/compare-checkpoint-tails-under-mixed-load/) provides the storage-layer acceptance context.

Primary sources reviewed January 1, 2027: [Abaqus 2026 Restarting an Analysis](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEANLRefMap/simaanl-c-restart.htm), [RESTART keyword](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-restart.htm), and [Abaqus execution guide](https://docs.software.vt.edu/abaqusv2026/English/SIMAPDFResources/EXECUTION.pdf).
