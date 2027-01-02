---
layout: resource
title: "HPC workflow critical path and deadline audit"
seo_title: "HPC Workflow Dependency Critical Path and Deadline Audit"
description: "Calculate dependency-only completion time and task float in a scientific workflow using a bounded, offline Python tool with a tested synthetic fixture."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable workflow qualification tool
permalink: /guides/workflow-critical-path-audit/
---

An HPC workflow may contain two simultaneous solvers, a common data preparation step and an output validation barrier. Adding compute to the wrong stage can leave the completion time unchanged. Conversely, adding the elapsed times of independent stages can make an otherwise feasible deadline appear impossible. Before negotiating wall-time or procuring more accelerators, work out what the declared dependencies alone permit.

Download the [Python dependency audit](/assets/lab-tools/workflow-critical-path-audit.py), [synthetic manifest](/assets/lab-tools/workflow-critical-path-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). The script reads a local file using only the Python 3 standard library. It never launches jobs, interacts with a scheduler or opens simulation data.

## A dependency lower bound, not a booking model

The input describes a directed acyclic graph (DAG) of non-preemptive stages, each with a fixed positive integer duration in milliseconds. All stages are required and can begin when their predecessors finish; unrelated ready stages may execute concurrently. Unlimited resources and no additional start delays are assumed. The duration of a stage must include any transfer, synchronization or validation intrinsically inside the stage, or those operations need explicit stages and dependencies of their own. Include final output acceptance, not just solver termination.

Dask's [task graph specification](https://docs.dask.org/en/stable/graphs.html) describes graph-based execution with dependency information. Python 3.13's [graphlib documentation](https://docs.python.org/3.13/library/graphlib.html) explains the acyclic ordering necessary for dependency-respecting execution. The utility is a separate implementation; it does not parse a Dask graph, invoke Python's TopologicalSorter, interpret Slurm dependency semantics or schedule resource allocations. Pin and validate the actual runtime and failure semantics separately.

For each stage, its earliest start equals the largest earliest finish among its direct prerequisites (zero for a source). Add its duration to get its earliest finish. The maximum finish across all stages is the dependency-only makespan, equivalent to the longest weighted path through the DAG. A reverse traversal derives the latest allowable finish for each stage that preserves that ideal makespan. Total float is the difference between latest and earliest finish. Zero float identifies stages on at least one critical path; ties may produce several critical paths. The printed path is just one deterministic representative. A task with positive float can be delayed by no more than that amount in the ideal schedule if other tasks remain unchanged; consuming float on multiple tasks can interact.

Do not confuse the sum of durations with node-hours: a seven-second stage might require multiple accelerators while a staging step uses only one CPU. Nor does this method measure actual overlap or derive a trace from separate node clocks. Use a consistent scenario and record where each duration came from; values may be fixed design budgets or measured stage durations under explicitly documented conditions. In the latter case, the result is conditional on those durations and is not a statistically valid lower bound for a different run. Per-stage percentile estimates are not an end-to-end percentile.

## Manifest and output

| Field | Meaning |
| --- | --- |
| revision | A short sanitized identifier for this exact phase definition |
| deadline_ms | Positive elapsed-time budget from common release through final acceptance |
| tasks | 1–1024 unique stages, at most 8192 total edges |
| id | Short sanitized stage identifier, independent of execution rank |
| duration_ms | Positive integer milliseconds for the complete stage |
| after | IDs of all predecessors that must finish before this stage can start |

Total duration is bounded by 2^53−1 milliseconds, and input size by 262,144 bytes. Unknown dependencies, cycles, self-edges, duplicates, noninteger values, unknown fields and malformed input are rejected. The algorithm processes ready nodes in deterministic ID order and traverses the dependency graph in reverse to calculate float. Its time complexity is O((V+E) log V) or better for the bounded graph, including the ready queue; storage scales with nodes and edges, not the time domain.

Exit status 1 means **hold**: even the dependency-only schedule misses the deadline at the supplied durations. Exit 0 means **eligible for review**, not a capacity guarantee. Exit 2 means the manifest is invalid. A graph fitting its deadline can still fail because of queue time, constrained resources, license contention, competing I/O, retries, thermal limits or omitted work.

## Traceable synthetic case

```text
                          solve-a 7 s
                         /            \
release -> stage 2 s ---               ---> validate 2 s -> export 1 s
                         \            /
                          solve-b 4 s
```

The diagram describes the supplied synthetic graph, not a cluster observation. Both solver branches must finish before validation starts. The 11-second deadline is deliberately too short.

```console
$ python3 workflow-critical-path-audit.py workflow-critical-path-fixture.json
```

These are actual results from the local synthetic fixture executed January 2, 2027. No application, GPU or scheduler benchmark was executed.

| Report field | Observed value |
| --- | --- |
| status | hold |
| dependency_only_makespan_ms | 12000 |
| sum_task_duration_ms | 16000 |
| deadline_margin_ms | −1000 |
| one_critical_path | stage, solve-a, validate, export |
| solve-b total_float_ms | 3000 |
| Exit status | 1 |

Shortening solve-b by one second does not change this critical path; shortening solve-a by one second reduces the dependency-only makespan to 11 seconds if all other values remain fixed. The alternate branch then has two seconds of float. The unit suite exercises the known-answer case, ties, a 1024-stage chain, malformed and cyclic inputs, CLI return codes and 500 seeded random DAGs against a separate exhaustive path enumeration oracle.

## From dependency audit to an acceptance test

1. Establish the result definition and its release-to-acceptance boundary. Use a small immutable input, pinned solver and runtime versions, validated mesh or dataset and predeclared accuracy gates. Document all required stages, including staging, setup, license acquisition where appropriate, validation, checkpoint and export; distinguish intrinsic duration from readiness delay.
2. Build two isolated qualification scenarios with the same mathematical output requirements. For actual duration evidence, capture stage start and completion on one reliable elapsed-time basis or use explicitly calibrated cross-node clocks, and reconcile event identities and failed attempts. Repeat at intended concurrency; duration can change with overlap or resource contention. Do not silently omit outliers or retries.
3. Enter the durations for a declared scenario and run the tool. If invalid, repair the dependency specification rather than discarding a stage. If held, identify the gating chain and consider accelerating or safely restructuring it. Verify correctness after any algorithmic change; never remove validation to improve turnaround.
4. If eligible, build the resource-constrained plan: each stage requires its own device count, memory, topology, license, storage and fabric budgets; compare the modeled overlap to scheduler placement and actual allocation evidence. Review common failure paths and rejected outputs. Read the [ensemble deadline planner](/guides/ensemble-deadline-planner/) for a separate homogeneous fixed-wave capacity model and the [acceptance release planner](/guides/acceptance-release-planner/) for evidence-gated prerequisites. None substitutes for a full scheduler feasibility model.
5. Qualify the complete workflow with an end-to-end timer and an accepted scientific result. Compare observed accepted results, elapsed time and cost under pinned configurations. Unexpected ready-stage delay, resource contention or recomputation must remain visible. For an invalid or regressed candidate, stop qualification and restore the known-good versioned workflow recipe; do not cancel unrelated jobs or overwrite valid outputs. The offline audit itself does not make changes and requires no rollback.

See [Slurm dependency failure acceptance](/writing/slurm-dependency-failure-acceptance/) for failure and restart behavior and the [HPC engineering field library](/guides/engineering-field-library/) for other release criteria.
