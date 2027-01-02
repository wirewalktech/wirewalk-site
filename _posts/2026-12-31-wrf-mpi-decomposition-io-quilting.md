---
layout: post
title: "Size WRF MPI decomposition and I/O quilting by forecast deadline"
seo_title: "WRF 4.7.1: MPI Domain Decomposition and I/O Performance"
description: "Compare Weather Research and Forecasting MPI patch shapes and optional I/O ranks using complete forecast outputs, wall time and restart validation."
summary: "Qualify processor-grid shape separately from output handling to find the least costly configuration that delivers usable weather fields by deadline."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/wrf-mpi-decomposition-io-quilting/
tags: [WRF, Weather Modeling, MPI, NetCDF, Parallel Storage, HPC, Benchmarking]
content_type: How-to
domain: HPC application performance
application: WRF
app_family: open-scientific-applications
---

A weather-modeling cluster should be judged by accepted forecasts delivered before an operational deadline. WRF integration can scale well and still miss delivery windows because irregular domain decomposition, nested domains, memory pressure or history-file writes consume the recovery margin.

This plan targets a validated WRF 4.7.1 MPI build. The UCAR [computation guide](https://www2.mmm.ucar.edu/wrf/users/wrf_users_guide/build/html/wrf_software.html) describes distributed memory decomposition and optional I/O quilting. The [namelist reference](https://www2.mmm.ucar.edu/wrf/user_guide/namelist_variables.html) documents the processor-grid controls. No WRF benchmark was executed for this guide.

## Establish the full forecast case

Use a bounded historical, non-operational test case with fixed initial and boundary conditions. Carry the actual WRF version/build configuration, input files, physics and nested domains, grid spacing, time-step settings, output fields and history/restart intervals into independent scratch directories. Use completed, valid preprocessing output from a known-good run. Include the preprocessing stage separately when comparing full forecasting workflows.

Record the domain dimensions, precipitation and physical-variable acceptance criteria, expected time records and permitted difference from a trusted numerical reference. Use scientifically relevant regional or field-specific tolerance rather than only byte-for-byte comparison. Compare completed forecast duration, including history-file delivery.

## Compare patch geometry with fixed rank count

WRF's distributed-memory decomposition assigns a spatial patch to each compute rank and exchanges neighboring data. For the same number of MPI ranks, alternate patch arrangements can lead to different boundary lengths and local workloads. The application permits explicit `nproc_x` and `nproc_y` in the `&domains` section. The default setting of `-1` for both leaves their determination automatic.

For a large rectangular domain with adequate cells per patch in both axes, reserve 64 compute ranks and disable quilting initially. Compare automatic selection with grids such as 8x8 and 16x4. The example shows only changed entries in two existing namelist records:

```text
&domains
 nproc_x = 8,
 nproc_y = 8,
/
&namelist_quilt
 nio_tasks_per_group = 0,
 nio_groups = 1,
/
```

Merge these keys into the complete existing namelist. Retain all other keys and domain values. Use 16 and 4 for the alternative, or retain both defaults for the automatic case. Check that each domain, including nests, supports the requested decomposition and that the physical node layout remains comparable. Do not shrink the model domain to make a layout fit.

Launch from the separate staging case directory using validated MPI integration:

```bash
mpirun -np 64 ./wrf.exe
```

Check process exit status, rank-zero `rsl.out.0000` and error logs from all ranks. Record actual task layout, model-step and history-output timings, wall time and output file sizes. Confirm complete expected history files and forecast timestamps.

## Isolate I/O as a capacity tradeoff

WRF can reserve MPI processes for output, using `nio_tasks_per_group` and `nio_groups`. The UCAR guide explicitly cautions that quilting can be unstable. It applies to `wrf.exe`; keep preprocessing outside this experiment.

With 64 compute processes, an isolated candidate can add two output ranks in one group. Reserve enough resources for all 66 tasks before the launch:

```text
&namelist_quilt
 nio_tasks_per_group = 2,
 nio_groups = 1,
/
```

```bash
mpirun -np 66 ./wrf.exe
```

Keep the 8x8 **compute** grid unchanged. Confirm 64 integration ranks and two I/O ranks in runtime evidence. Use separate directories because output naming and restart behavior must be validated. Hold output fields and cadence constant. The two-rank addition is a resource-cost tradeoff, distinct from a fixed 64-task experiment. For a fixed 64-task budget, construct a supported 62-compute-rank decomposition plus two I/O ranks only if the geometry is viable, and compare against a corresponding 62-compute baseline. Do not silently assign 66 tasks to 64 slots.

## Choose against the deadline and completeness criteria

Check actual NetCDF files with the site's approved tools, including `ncdump -h` on representative history and restart files. Verify domain count, times, dimensions, required fields, data integrity and output of a staged restart. A valid header does not prove field correctness; compare values and agreed meteorological metrics.

Record integration and writing times, complete forecast time, allocated core-hours, peak memory and shared-filesystem behavior across repeat runs. If quilting stalls, writes incomplete data or fails restart, stop the staging job and return to the known-good synchronous configuration. Select a decomposition and I/O strategy based on verified deadline margin, complete downstream-readable outputs and resource cost rather than average integration speed alone.

**Primary sources:** [WRF release history](https://github.com/wrf-model/WRF/releases), [UCAR WRF computation and quilting](https://www2.mmm.ucar.edu/wrf/users/wrf_users_guide/build/html/wrf_software.html), [UCAR namelist controls](https://www2.mmm.ucar.edu/wrf/user_guide/namelist_variables.html).

Related engineering method: [WRF staggered winds: qualify tile boundaries before distributed destaggering](/writing/wrf-staggered-wind-tile-ownership-qualification/).
