---
layout: post
title: "COMSOL cluster sweeps: benchmark concurrent simulations and parameter integrity"
seo_title: "COMSOL Cluster Sweep and Parametric Sweep HPC Benchmark"
description: "Compare distributed parametric sweeps with separate Cluster Sweep jobs using COMSOL 6.3, case manifests, scheduler capacity and accepted throughput."
summary: "Choose the COMSOL execution strategy that completes a set of validated parameter cases within memory, storage and scheduling constraints."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/comsol-cluster-parametric-sweep/
tags: [HPC, COMSOL, Simulation, Scheduling, Benchmarking, CPU]
content_type: How-to
domain: HPC application performance
application: COMSOL Multiphysics
app_family: commercial-simulation
---

A multiphysics study may consist of a single large coupled solve, a sequential continuation series, or hundreds of independent parameter combinations. Those workloads need different cluster layouts. A fast individual model does not necessarily produce the fastest complete design campaign.

This runbook is grounded in COMSOL 6.3's Cluster Sweep documentation and COMSOL's command-line knowledge base. It is an unexecuted staging procedure for a site with an installed, entitled solver and supported cluster integration.

## Identify independent work before distributing it

A parametric sweep within one COMSOL instance may be necessary when the solver reuses the solution from an earlier parameter value. Separate jobs can start from different initial values, so distributing dependent continuation steps may change convergence. Ask the model owner which states are physically independent and lock tolerances, initialization, meshes and requested outputs.

Build a case manifest. Include a stable case ID, all parameter values and units, model hash, expected study and required numerical checks. Explicitly distinguish a Cartesian combination sweep from a specified list of parameter tuples. An accidentally expanded sweep may multiply license, memory and storage demand.

COMSOL supports distributing independent parametric cases across compute processes in one cluster job. A Cluster Sweep submits separate batch jobs and offers controls for combining completed results. A local Batch Sweep can also launch multiple independent COMSOL instances. Select the model's execution mode deliberately.

## Configure and stage three candidates

In COMSOL 6.3, enable Batch and Cluster under Show More Options, where needed, and add a Cluster Sweep study node. Enter the required parameter combinations. Configure the external jobs through the supported cluster settings, keeping the same model input and the same underlying solver controls. If results will be merged into a parent model, decide whether to synchronize solutions or accumulated probe tables and budget the receiving storage and memory accordingly.

Start with a small subset that includes an expensive case, an easy case and a boundary condition likely to challenge convergence. Use only an approved test queue. The site integration must know where to submit child jobs and which filesystem paths are visible from the cluster nodes.

| Candidate | Layout | Decision metric |
|---|---|---|
| A | One process group, sequential cases | Correct baseline for each case |
| B | One distributed job with independent cases assigned across its processes | Throughput and variability |
| C | Cluster Sweep with separate jobs and controlled concurrency | Time to all accepted cases and retry cost |

To execute a prepared Cluster Sweep model using the documented Linux command-line approach, use an immutable model file and a unique output filename.

```bash
comsol batch -mode desktop -inputfile sweep.mph -outputfile sweep-results.mph
```

The knowledge base explains why the explicit mode is important. In ordinary command-line batch execution, COMSOL can skip the external Batch Sweep and Cluster Sweep nodes. Verify that the expected child jobs were actually submitted. Do not launch the parent from an allocation that forbids nested job submission, and do not replace an existing result file.

## Account for the entire design campaign

Capture submission time, allocation start, completion time, solver elapsed time, peak memory per job, cores and nodes consumed, child status and result location for every case. Preserve both the requested and actual parameter tuples. Record waiting and retry time separately from solve time.

Use accepted cases per wall-clock hour as the primary campaign metric, calculated from submission until the final required result is accepted. Also report allocated core-hours per accepted case and worst-case memory. These metrics expose oversubscription and long-tail cases that a mean solve timer can conceal.

Validate every expected case against the manifest. Compare evaluation of a reference quantity, solver convergence, relevant flux or conservation checks and file readability. Missing cases and duplicate results require resolution even when the parent reports completion.

A follow-up concurrency sweep should increase the number of simultaneous independent jobs while holding cores and memory per case constant. If throughput stops improving, inspect scheduler limits, entitlement availability, shared scratch traffic and output synchronization. Return to the last validated concurrency limit if failures or missing results appear.

## Primary documentation

- [COMSOL 6.3 Cluster Sweep study node](https://doc.comsol.com/6.3/doc/com.comsol.help.comsol/comsol_ref_solver.36.042.html)
- [COMSOL Knowledge Base 1250: running parameter, batch and cluster sweeps from the command line](https://www.comsol.com/support/knowledgebase/1250)
- [COMSOL guide to the Cluster Sweep node](https://www.comsol.com/blogs/how-to-use-the-cluster-sweep-node-in-comsol-multiphysics)
