---
layout: post
title: "Choose OpenFOAM decomposition and I/O by completed CFD workload"
seo_title: "OpenFOAM v13 HPC: Domain Decomposition and Parallel I/O"
description: "A controlled strong-scaling and parallel file-handler acceptance procedure for OpenFOAM CFD cases, from decomposition to valid post-processed fields."
summary: "Separate mesh partition efficiency, solver scaling and parallel file-handling cost before buying CPU cores or tuning the filesystem for CFD."
date: "2026-12-26T12:03:00-05:00"
category: Scientific Computing
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/openfoam-domain-decomposition-io-acceptance/
tags: [OpenFOAM, CFD, MPI, Parallel Storage, HPC, Benchmarking]
content_type: Technical guide
domain: Scientific applications
application: OpenFOAM
app_family: open-scientific-applications
---

A fluid simulation can have attractive per-iteration scaling and still deliver little usable throughput if partitioning, field output or reconstruction dominate the end-to-end workflow. Domain decomposition affects which ranks exchange boundary data, how cells and work are balanced, and how the application writes its results to the filesystem. Compute-node sizing for CFD should therefore be qualified on completed, accepted field data rather than loop timing alone.

This procedure is specifically for **OpenFOAM Foundation version 13**, using the [v13 parallel execution guide](https://doc.cfd.direct/openfoam/user-guide-v13/running-applications-parallel). Other OpenFOAM distributions and releases have distinct application and utility conventions. The commands below are a proposed experiment with no executed solver or filesystem benchmark.

## 1. Freeze the case and numerical acceptance

Copy an approved small but realistic tutorial or scientific case into independent writable work directories on the approved staging filesystem. Preserve the original mesh, initial and boundary conditions, solver settings, tolerances, time-step control and output cadence. Never run decomposition or reconstruction on the only copy of research output.

Record mesh cells and intended simulation interval. Specify what constitutes an accepted result before comparing performance: completion of the same simulated duration, bounded residuals, conservation or other relevant observables where the science owner defines them. Different decomposition or processing order may alter floating-point trajectories, so an application-defined tolerance is more helpful than blindly requiring bitwise equality.

## 2. Compare decomposition methods with matched resources

In the Foundation v13 guide, `decomposePar` uses settings in `system/decomposeParDict`, where the subdomain count must equal the intended MPI rank count. Geometric decomposition splits spatially according to specified factors; Scotch uses the mesh connectivity, with the objective of reducing interprocessor boundaries. Neither guarantees optimal time to solution for every geometry.

For a controlled eight-rank design, obtain the distribution's dictionary template with `foamGet decomposeParDict` only in a new, approved case lacking that file, and review its header and settings. Compare an existing geometric split whose factors multiply to eight with the following two-key setting in a separate candidate copy of the dictionary:

```text
numberOfSubdomains 8;
method scotch;
```

Preserve all required dictionary structure. Record the mesh cell distribution and processor-boundary information emitted by the utility; a balanced number of cells need not equal balanced work when different regions have different physics. Observe runtime imbalance and the cost of processor exchanges as well as preprocessing elapsed time.

In an appropriately sized, isolated eight-task MPI allocation with the case on shared storage and the supported `foamRun` solver module selected in its control dictionary, use the site's validated launcher. For example, under a compatible Open MPI allocation:

```bash
decomposePar -case "$case_dir" -fileHandler uncollated > decompose.log
mpirun -np 8 foamRun -case "$case_dir" -parallel \
  -fileHandler uncollated > solve.log
reconstructPar -case "$case_dir" -fileHandler uncollated > reconstruct.log
```

Set `case_dir` to the dedicated copy. Check exit status, log completeness and scientific results at each stage; abort rather than reconstruct incomplete or failed data. The site's MPI launcher may instead be a supported `srun` configuration. Do not use an independently built MPI executable or bypass scheduler placement.

## 3. Change file handling as a separate experiment

The Foundation v13 documentation describes uncollated per-rank directories and a collated format in which field data are aggregated for writes. Collation can reduce file count, but it changes communication patterns, memory requirements and the potential critical path of writes. It is not universally faster.

Repeat the same decomposition and solver experiment in a fresh case copy, substituting the collated handler consistently in decomposition, solver and reconstruction where supported by the installed utilities. Confirm each utility's `-help`. If using the threaded collated write path, check the MPI build's thread support; the guide warns about hangs or crashes without this support. When using Open MPI the documented inspection is:

```bash
ompi_info -c | grep -oE 'MPI_THREAD_MULTIPLE[^,]*'
```

The guide identifies file-buffer settings and a way to disable threaded writes where necessary. Use a site-approved per-case or isolated configuration; do not edit a shared OpenFOAM installation. Capture memory consumption and file-handler configuration, including buffer settings, since a smaller file count does not guarantee cheaper writes. If the test hangs, stop only your test job, preserve its logs and return to the known-good uncollated case.

## 4. Require a complete scientific output

Compare fixed-size decompositions across resource counts only after first isolating method and I/O effects at one count. Each candidate should have a new run directory and matched output schedule.

| Evidence | Architecture implication |
| --- | --- |
| Decomposition elapsed, cell/rank and processor-boundary distribution | Separates preprocessing and communication-shape costs from solver throughput. |
| Solver elapsed and achieved simulated time | Useful time to solution, unlike an isolated fast kernel or a differing number of time steps. |
| Output file count, bytes, write latency and storage pressure | Shows metadata and I/O demand; instrument using approved storage tools. |
| Reconstruction or post-processing elapsed and success | Captures the actual completed deliverable, especially when visualization expects merged fields. |
| Numerical acceptance and peak memory | Disqualifies candidates that change the science or exhaust host resources. |

Report strong-scaling speedup against a fixed mesh and resource baseline; disclose whether timings include output and reconstruction. Consider allocated CPU-hours per accepted case, not only speedup. A physics-heavy region may justify a different partition method, whereas file handling may need separate tuning on a metadata-constrained filesystem. Neither observation alone justifies a fabric or storage purchase.

**Sources:** [Foundation OpenFOAM v13 parallel operations](https://doc.cfd.direct/openfoam/user-guide-v13/running-applications-parallel), [running applications](https://doc.cfd.direct/openfoam/user-guide-v13/running-applications), [v13 dam-break tutorial and reconstruction](https://doc.cfd.direct/openfoam/user-guide-v13/dambreak).

[More in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).
