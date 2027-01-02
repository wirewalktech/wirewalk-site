---
layout: post
title: "WRF: qualify restart boundary continuity before sizing short batch allocations"
seo_title: "WRF 4.4 Restart File and Climate Field Continuity Validation"
description: "Test WRF restart intervals, state files, time-axis continuity, and scientific field agreement before optimizing scheduler allocation length."
summary: "Compare a continuous forecast with a segmented restart, check every output timestamp and field, then size restart overhead and storage."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/wrf-restart-checkpoint-continuity-validation/
tags: [WRF, Weather Modeling, Restart, Checkpoints, MPI, NetCDF]
content_type: How-to
domain: HPC application performance
application: WRF
app_family: open-scientific-applications
reference_topics: [applications, reliability, storage, schedulers]
---

A weather-model workflow that runs for several forecast hours in one job is not automatically equivalent to the same experiment split across multiple batch allocations. Restart boundaries must preserve the intended model state and temporal output contract. A hidden gap or duplicate timestamp can contaminate a postprocessing pipeline; a missing restart variable or altered physics setting can create a much more serious scientific difference. The scheduler and filesystem can both report success while the scientific workflow has failed.

This runbook is scoped to WRF-ARW 4.4 and its [versioned User's Guide, Chapter 5, Restart Run](https://www2.mmm.ucar.edu/wrf/users/docs/user_guide_v4/v4.4/users_guide_chap5.html), with the project's [restart exercise](https://www2.mmm.ucar.edu/wrf/site/online_tutorial/restart_exercise.html) as a supplemental reference. Sources reviewed January 1, 2027. No WRF simulation, restart write time, or physical cluster benchmark was conducted here. An independent synthetic timestamp/field-check fixture was executed locally as a testing aid.

## Design a two-segment known-reference case

Start with a validated single-domain real-data case that produces an agreed, numerically stable forecast. Use the actual locally approved WRF binary and its matching namelist options. Archive the input `wrfinput_d01` and boundary file `wrfbdy_d01` (and all required ancillary inputs) with hashes, and confirm boundary-time coverage through the final simulation time. For the first comparison use the same physics, domain, timestep, MPI decomposition, executable, I/O mode, thread count, and environment. Do not combine changing the processor layout with changing restart behavior.

Use two independent working-directory trees:

- Continuous reference: a two-hour forecast with 30-minute history output and a restart interval of 60 simulation minutes.
- Segmented trial: the same initial condition and diagnostics, run for one hour, then resume that state for the second hour.

Those intervals are examples. They must be supported by the case's actual integration timestep and input boundary times. Keep the history and restart intervals identical in the initial comparison. WRF's documentation defines `restart_interval` in simulation minutes, which is not scheduler wall-clock time. A one-hour simulated interval may require a very different actual allocation.

In the validated namelist, align its existing absolute start/end timestamps and `run_*` fields. The following is a partial illustration for the initial one-hour segment starting at the input dataset's verified time, with all other model and calendar settings retained.

```fortran
&time_control
 run_days = 0,
 run_hours = 1,
 run_minutes = 0,
 run_seconds = 0,
 history_interval = 30,
 restart_interval = 60,
 restart = .false.,
 io_form_restart = 2,
/
```

Set the continuous reference's duration to two hours and its matching end timestamp accordingly. Both runs write restart states on the same interval, so the uninterrupted timing includes checkpoint writes too. Run the initial split under a supported MPI launcher using the exact approved rank geometry, for example four assigned ranks.

```bash
cd split-case
mpiexec -n 4 ./wrf.exe > launch.initial.log 2>&1
find . -maxdepth 1 -name 'wrfrst_d01_*' -printf '%s %f\n'
```

Verify the actual exit status and all rank logs, confirm successful completion of the planned first-hour simulation, and verify that a readable restart state exists at precisely that simulated time. A pathname alone is not evidence of a complete write. Where the build and I/O mode use standard readable NetCDF, a header inspection with the site-approved NetCDF utilities is one initial check. Larger states can require different file representations, so confirm format and support before relying on this check:

```bash
ncdump -h "wrfrst_d01_YYYY-MM-DD_HH:MM:SS" > restart-header.txt
```

Replace the literal timestamp with the exact validated restart filename. Archive the immutable restart state and all log/namelist evidence after WRF has exited. Never run two jobs in the same directory writing the same filenames.

## Continue the saved state with a deliberate output-time policy

Edit a copy of the namelist so its `start_*` fields match the restart's actual date/time and end fields match the reference's final time. Set `restart = .true.` and run for the remaining duration (one hour in the example). The WRF guide describes changing the start and end times for the continuation. Maintain the same MPI and thread layout and all other scientific configuration. Do not rerun the initialization tool in a way that substitutes new initial state for the restart.

The 4.4 guide documents `write_hist_at_0h_rst` for writing a history output at the beginning of a restarted run and `override_restart_timers` when intentionally changing output intervals. Choose the desired boundary output policy before the test, rather than altering both options to hide duplicate or missing files. The simplest initial trial preserves interval settings and avoids duplicate boundary outputs; if a repeated time is deliberately written, explain how the postprocessor selects one canonical time and checks any duplicate fields for equality. Preserve raw source files.

WRF's documented split-file restart format `io_form_restart = 102` creates pieces associated with processors. The initial test deliberately uses the existing regular restart path; if a large state requires a split-file format, separately qualify the complete piece set, file count and same-rank restart. Do not assume that files can be restored on a different decomposition simply because a single-file NetCDF reader succeeds on a history product.

## Check timestamps and actual scientific fields

Read the model time coordinate inside every history record, not only the file suffix, because one file may contain multiple records. Index by domain, time, variable, dimension order and grid. Confirm that both cases cover identical expected times from the validated input through the final time and that every selected field is present at every comparison time. A deliberate deduplication policy must be explicit and should never silently mask conflicting values.

For each agreed atmospheric observable, compare full fields at common timestamps and relevant derived values, not only scalar means. Use proper units; for example, WRF's perturbation quantities require their documented transformations for a derived physical temperature or full pressure if that is the compared observable. Verify dimensions, missing/fill masks and nonfinite values before numerical metrics. For cumulative precipitation, use a scientist-defined test that takes accumulation or reset behavior and any bucket variables into account; differences across a restart may be hidden by matching the final scalar alone. Establish absolute/relative tolerance from scientific requirements prior to execution. Same-version, same-layout restarts should be tested for exact equality where appropriate; where exact equality is not achieved, investigate the numerical reason before accepting a tolerance.

The following small independent Python fixture tests the admission logic for an artificial four-record scalar stream. It is not output from WRF or NetCDF. Use this idea on actual extracted timestamps and arrays, with per-variable tolerances and shape/mask checks.

```python
expected = ["00:30", "01:00", "01:30", "02:00"]
reference = [1.0, 2.0, 3.0, 4.0]
segments = [("00:30", 1.0), ("01:00", 2.0),
            ("01:30", 3.03), ("02:00", 4.0)]
def check(records):
    times = [t for t, _ in records]
    if times != expected:
        return "HOLD: time-axis mismatch"
    largest = max(abs(v-r) for (_, v), r in zip(records, reference))
    return f"{'PASS' if largest <= 0.01 else 'HOLD'}: max delta={largest:.3f}"
print(check(segments))
print(check(segments + [("02:00", 4.0)]))
assert check(segments).startswith("HOLD")
assert "time-axis" in check(segments + [("02:00", 4.0)])
```

The local Python run yielded:

```text
HOLD: max delta=0.030
HOLD: time-axis mismatch
```

A plausible looking final value has not passed the full-history test.

## Commission the batch allocation and storage plan

Once scientific continuity passes, measure observed wall time from the start of integration to the required restart write and process exit, time to stage and reopen restart files, path-specific storage bytes and file counts, and subsequent forecast execution. A suggested budget is the longest observed duration for a representative integration segment plus an approved reserve for variable compute and I/O tails. Simulated minutes are not a fixed wall-clock predictor across meteorological cases or rank geometries.

For an ensemble, multiply storage by actual concurrent retained restart generations, not just history file size; ensure quota, metadata capacity and access controls. Keep valid restart state immutable until the resumed segment has passed. If a continuation aborts or field/time continuity fails, rollback to the last known-good segment state or uninterrupted baseline, not a half-written newest checkpoint.

Finally test alternative MPI decompositions as independent reference/split pairs; do not infer valid restart support from strong scaling alone. See the [WRF decomposition and I/O quilting guide](/writing/wrf-mpi-decomposition-io-quilting/), [Slurm checkpoint and requeue contract](/writing/slurm-checkpoint-signals-requeue-contract/) and [scientific application collection](/applications/open-scientific-applications/). The decision is valid forecast throughput including checkpoint overhead, not the nominal duration or fastest first segment.

Related engineering method: [WRF precipitation buckets: reconcile counters across output shards](/writing/wrf-precipitation-bucket-counter-reconciliation/).
