---
layout: post
title: "LS-DYNA MPP scaling: qualify timing-guided decomposition"
seo_title: "LS-DYNA MPP Decomposition and Scaling Benchmark Guide"
description: "Evaluate LS-DYNA R16 element workload and contact imbalance with timing-guided decomposition, balanced rank layouts and matched explicit result checks."
summary: "Use representative event timing and per-part workload to determine whether MPP decomposition can improve a model's accepted time to solution."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ls-dyna-mpp-decomposition-scaling/
tags: [HPC, LS-DYNA, FEA, MPI, CPU, Performance]
content_type: How-to
domain: HPC application performance
application: Ansys LS-DYNA
app_family: commercial-simulation
---

In an LS-DYNA MPP explicit dynamics calculation, domain decomposition determines how the mesh and its associated calculations are assigned to MPI processes. A shell element, a complex constitutive calculation and active contact each present different costs. A geometric partition can distribute the number of elements evenly and still leave ranks with substantially different workloads as the model evolves.

This guide follows LS-DYNA R16 documentation and Ansys' technical guide to explicit analyses. The workflow tests a decomposition estimate informed by a previous representative run, then checks whether that estimate transfers to the target workload. It is documentation-based and does not claim measured LS-DYNA performance.

## Freeze the event and choose the expensive window

Use an authorized explicit model and fix the deck, includes, solver release, precision, mass-scaling controls, contact, materials, event termination and output configuration. Prepare a known acceptable baseline result. Record the relevant crash or deformation interval, expected physical end time, acceptable energy balance and prescribed response histories, such as displacement, acceleration or force at monitored locations.

Start with a production-representative rank count and preserve the default decomposition. Verify actual MPI transport, processor placement, node assignment and memory. Use separate working directories and keep the original input unmodified. Make sure scheduler-approved scratch and durable results are available.

For a model with strongly changing contact, a timing window during early free flight will provide little evidence about later contact work. Select a range of solver cycles from the baseline that represents the expensive part of the event. More than one region may be needed if different parts dominate in different phases.

## Collect part-level element calculation timing

LS-DYNA's explicit technical guide documents collection of timing information through `*CONTROL_MPP_PFILE`. In a test copy of the deck, incorporate the following configuration using the release's documented keyword format. The cycle numbers are chosen for illustration of the syntax; substitute a range supported by your baseline's cycle history.

```text
*CONTROL_MPP_PFILE
decomposition { timing_start 1000 timing_end 1100 }
```

At normal termination, verify the resulting `DECOMP_TIMINGS.OUT` timing file exists in the run directory. The timings represent element calculations by part, so this does not directly solve every possible contact imbalance. Preserve the part ID mapping, selected cycles and input digest alongside the file. Do not modify or reuse timing information across unrelated models.

In a second clean working directory with the same input model and a verified copy of that file, supply its path in the corresponding decomposition configuration:

```text
*CONTROL_MPP_PFILE
decomposition { timing_file DECOMP_TIMINGS.OUT }
```

Merge the control fields into the existing model's valid MPP configuration rather than creating contradictory definitions. Confirm the log shows the intended setup was used. Use the site-supported LS-DYNA MPI launch procedure with the same rank count, placement, precision and binary for both configurations.

## Compare the default and timing-guided paths

| Case | Decomposition basis | Rank layout |
|---|---|---|
| A | Installed release's normal settings | Baseline placement |
| B | Prior part timing, matched model | Same placement |
| C | Selected better decomposition | Different rank count within one node set |
| D | Selected better decomposition | Different node count at fixed total ranks where feasible |

Keep the timing collection run separate from the main A/B comparison because collecting diagnostics can introduce costs. Read the usual diagnostic files, including `d3hsp` and applicable `mes*` files, and retain result histories. Capture simulation progress over physical time, elapsed runtime and allocated rank-hours. Include I/O stages and output data size.

If elapsed time fails to improve at equal ranks, investigate whether the active contact region or other work dominates rather than element computation. Ansys also documents MPP keywords for changing decomposition direction and the grouping of parts. Those choices need their own matched experiments with model-specific geometry and contact behavior. Avoid stacking them on top of the timing configuration in the first comparison.

## Gate promotion on physics and stability

Compare complete physical time and required histories from the accepted baseline, such as energy components, force-displacement response and failure criteria. Review the solver diagnostics and warnings. Report each candidate including failed runs, and reject any result that completes faster by changing the actual simulated event. If timing-guided decomposition does not provide repeatable improvement or degrades required engineering quantities, restore the original decomposition configuration without changing the validated physics. Record the model fingerprint and timing-window definition to prevent accidental reuse on unrelated production work.

## Primary documentation

- [Ansys LS-DYNA R16 Keyword Manual, Volume I](https://lsdyna.ansys.com/wp-content/uploads/2025/04/LS-DYNA_Manual_Vol_I_R16.pdf)
- [Ansys LS-DYNA Explicit Technical Guide, load imbalance and decomposition](https://lsdyna.ansys.com/wp-content/uploads/2025/08/LSDYNA_Explicit_Technical_Guide_v1.6.pdf#page=27)
- [LS-DYNA R16.3.0 release notes](https://lsdyna.ansys.com/wp-content/uploads/2026/10/Release_Notes_LS-DYNA_R16_3_0_rev0.html)
