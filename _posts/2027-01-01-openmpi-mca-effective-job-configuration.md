---
layout: post
title: "Capture the effective Open MPI MCA settings inside an HPC job"
seo_title: "Open MPI 5 MCA Parameter Provenance and HPC Run Reproducibility"
description: "Audit runtime MCA parameter values and their sources in Open MPI 5 before comparing job timings, transports or container images."
summary: "Use rank-zero parameter provenance and per-node evidence to qualify the MPI configuration that actually ran."
date: "2027-01-01T09:09:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/openmpi-mca-effective-job-configuration/
tags: [HPC, Open MPI, MCA, MPI, Reproducibility, RDMA]
content_type: Technical guide
domain: HPC software and runtime
---

An MPI performance comparison is hard to defend when the two runs did not use the same intended communication policy. A site-wide configuration file, a user's environment, an explicit launch option or runtime defaults can produce different effective Modular Component Architecture (MCA) parameters. The `ompi_info` output from a login node helps inventory a build, but cannot prove which options a launched MPI process saw.

This documentation-based procedure targets **Open MPI 5.0.5**. It supplements runtime and topology tests rather than replacing them. No MPI job was run for this article.

## Record the baseline before entering the allocation

Open MPI's [5.0.5 MCA documentation](https://docs.open-mpi.org/en/v5.0.5/mca.html) describes MCA frameworks, components, values and sources. Parameters can be influenced by multiple configuration channels. Runtime frameworks outside the Open MPI library, including PMIx and PRRTE, have their own configuration conventions. Keep their versions and applicable settings separately rather than assuming every runtime parameter will appear in an MPI-level listing.

Capture the executable and tool identities, Open MPI version, selected environment or container digest, scheduler allocation, rank placement and physical device inventory. Do not share full environment or module dumps containing tokens, paths or other sensitive values.

Use a site-approved Open MPI 5.0.5 installation:

```bash
command -v mpirun
command -v ompi_info
mpirun --version
ompi_info --version
ompi_info --param pml all --level 9
ompi_info --param mpi all --level 9
```

Repeat from the relevant node/image context. The official [runtime debugging options](https://docs.open-mpi.org/en/v5.0.5/app-debug/debug-options.html) identify MPI-layer controls and the use of higher information levels to expose additional parameters. A parameter listed by the build is not equivalent to a selected component or a working data path.

## Ask MPI rank zero to report effective values

Use an approved small two-node allocation, if available, and an existing validated host-buffer MPI test executable. Its correctness check must remain enabled. Let `CANARY` point to the actual executable inside the test environment and use the scheduler-approved launch integration. In a private scratch directory with sufficient space, a supported Open MPI launch arrangement can report parameter values supplied through user, file and internal API channels like this:

```bash
mpirun --mca mpi_show_mca_params enviro,file,api \
  --map-by ppr:1:node -np 2 "$CANARY"
```

In Open MPI 5.0.5 this parameter directs the rank-zero process in `MPI_COMM_WORLD` to report values and source. The comma-separated categories allow a focused record without relying solely on launch command arguments. In this release, environment and command-line sources are reported in the same category; an internal API source can indicate an override and deserves investigation. The same MCA documentation describes the `all` and `default` categories for a more detailed inventory. Retain output in approved private logs; even a parameter value can disclose deployment or file locations. Verify the actual option in `ompi_info` for the installed build; a vendor-patched build may behave differently.

Record rank-to-host mapping and verify that the launch uses both intended hosts. This command is a canary recipe, not a measurement or promise that a particular component will be selected. In particular, it does not prove that a parameter had an effect on any transport, protocol or collective algorithm, and rank zero cannot establish parameter equality across all ranks.

## Compare configuration and function separately

Create an allowlisted manifest that identifies which controls your experiment actually depends on: PML selection, transport library version, collective component policy, rank placement and container/library consistency. Compare effective parameter sources with the intended manifest, distinguishing a missing parameter or unset setting from an explicitly selected value. If a vendor package or application overrides a policy, treat the cause as an investigation, not a reason to set unrelated tuning knobs.

Collect per-rank or per-node identity through the test application or the site's approved wrapper, then confirm the actual data path using the relevant integration's runtime logging and communication tests. An identity mismatch in the inventory is a blocker even if one tiny message transfers successfully. Conversely, identical parameter values are a necessary comparison control but do not establish equal NIC topology, memory registration, fabric health or application correctness.

Run representative message sizes, rank counts and application correctness checks only after the configuration audit. Keep diagnostic logs bounded and disable extra profiling or verbosity during timed baseline tests. Some diagnostic modes add overhead; compare timing with an identical measurement configuration rather than assuming debug logging is free.

## Pass/fail and rollback

Pass if the recorded values and their provenance match the intended policy, the per-node software and placement match the experiment, and the canary's data checks pass. Record discrepancies and withhold performance conclusions until resolved. Restore the original environment and leave shared MCA configuration files unchanged; use transient options in the pilot rather than editing a global policy. Related: [UCX transport and GPU memory debugging](/writing/ucx-transport-gpu-memory-debugging/) and [Apptainer MPI/RDMA compatibility](/writing/apptainer-mpi-rdma-host-container-compatibility/).
