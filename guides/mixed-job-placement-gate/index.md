---
layout: resource
title: "HPC mixed-job placement feasibility gate"
seo_title: "HPC Capacity Planning: Test Mixed Whole-Node Jobs Against Eligible Pools"
description: "Use a bounded exact offline search to assign mixed-width HPC jobs to disjoint qualified node pools, with a concrete placement witness or explicit infeasibility/undecided result."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable architecture planning tool
permalink: /guides/mixed-job-placement-gate/
---

A cluster with fourteen idle nodes and a simultaneous demand for fourteen nodes can still fail the workload. If a four-node solver must use one qualified fabric island, and smaller jobs consume the only compatible nodes, aggregate free capacity does not answer whether every job can run. A greedy placement failure also does not prove that the architecture is too small: moving a flexible job may admit an otherwise stranded job. Screen such scenarios before requesting more hardware or rewriting scheduler policy.

Download the [offline Python placement gate](/assets/lab-tools/mixed-job-placement-gate.py), [synthetic JSON fixture](/assets/lab-tools/mixed-job-placement-fixture.json), and [MIT license](/assets/lab-tools/LICENSE.txt). Python 3 standard library only; no network, credentials, scheduler calls, or configuration writes. Original deterministic search, not an implementation of Slurm's selection logic.

## Build the eligible capacity model

Start from a dated, approved snapshot of physically distinct, available, **whole nodes**. Put each node in exactly one disjoint pool; within a pool, nodes must be interchangeable for every job declared eligible there. A pool could represent a validated homogeneous fabric island with matching accelerator type, memory capacity, software image, storage access and operational state. If eligibility differs for individual nodes, refine the pools before using this tool. Do not count the same node in two alternative pools. Do not assume a spare GPU in one node can be combined with one in another node to make a larger eligible whole node.

Every job has a fixed positive integer node width and a set of eligible pools. The entire job must be placed in **one** eligible pool; no spanning, partial admission, sharing or migration. All jobs require simultaneous exclusive nodes in a single static snapshot. This is a feasibility question, not a schedule, priority model or demand forecast.

| Field | Meaning |
| --- | --- |
| pools[].id | Short distinct pool identifier |
| pools[].nodes | Nonnegative count of eligible, available, interchangeable whole nodes |
| jobs[].id | Short distinct workload case identifier |
| jobs[].nodes | Fixed positive whole-node demand |
| jobs[].eligible_pools | Nonempty list of pools validated for the job |

Limits are 12 pools, 24 jobs, 100,000 nodes per pool or job, 1 MiB input, and 1–500,000 explored nonterminal search states. IDs use only letters, digits, underscore and hyphen (1–48 characters). Avoid customer, user, system and node identifiers in the file. Represent physical capacity separately in a private register. Missing eligibility evidence means the model should not include that pool as eligible.

## Search and interpret

The solver considers each job in a fixed order based on candidate-pool count, descending node width and job ID. For each it tries all eligible pools with adequate remaining capacity, preferring the smallest remainder. It memoizes only fully disproved states: a state is the index of the next job and the remaining capacity vector. Two necessary conditions prune states: remaining demand exceeds total capacity, or an individual remaining job cannot fit in any of its eligible pools. Neither condition is used as sufficient evidence of fit.

If a branch succeeds, the JSON contains the complete assignment and per-pool residual capacity. If all branches are ruled out, it reports infeasible **under the declared rules**. If the search budget expires, it reports undecided, not infeasible. This search is exponential in the worst case; a larger inventory is not automatically solvable here. A returned witness can be checked independently by adding each assigned job's width in its eligible pool and comparing with the original capacity.

The purely synthetic fixture describes pools A (6 nodes), B (5), C (3) and four jobs. Both solvers can use A or B, the two-node analysis is restricted to A, and the three-node preprocessing job can use B or C. Run in a scratch directory with the downloaded files:

```console
$ python3 mixed-job-placement-gate.py mixed-job-placement-fixture.json
{
  "assignment": {
    "analysis": "A",
    "preprocess": "C",
    "solve-large": "B",
    "solve-medium": "A"
  },
  "remaining_by_pool": {
    "A": 0,
    "B": 0,
    "C": 0
  },
  "requested_nodes": 14,
  "state_limit": 100000,
  "states_explored": 4,
  "status": "fits",
  "total_eligible_nodes": 14
}
```

Actual local execution January 1, 2027 using the synthetic fixture; these are not measured cluster capabilities. Every assigned job fits and all pools are exhausted. Changing a pool's node count or eligibility may invalidate the witness. A separate known-answer test uses two five-node pools and three three-node jobs, each compatible with both pools: demand is nine, total is ten, but no pool can place two jobs, so the result is infeasible. Another test needs backtracking when best-fit first creates a dead end. The independently enumerated exhaustive oracle checked 500 deterministic random small cases, including invalid total-capacity shortcuts. Seven local unit tests passed, including state-limit behavior and input validation.

| Exit | Meaning | Architecture decision |
| --- | --- | --- |
| 0 | Fits; complete witness | Verify each eligibility assumption and test separately in a disposable cluster pilot |
| 1 | Infeasible within declared model | Review pool geometry, workload concurrency and qualified hardware, not just aggregate nodes |
| 2 | Invalid or unreadable input | Repair the capacity/eligibility register |
| 3 | Undecided at search bound | Do not admit or reject capacity from this result; reduce scope appropriately or use a reviewed exact solver |

For a deliberate bound check, run:

```sh
python3 mixed-job-placement-gate.py mixed-job-placement-fixture.json --state-limit 1
```

The fixture cannot finish in one explored nonterminal state; the exit is 3 with no speculative assignment.

## Compare with real scheduler semantics

The [SchedMD Slurm 26.11 sbatch manual](https://slurm.schedmd.com/sbatch.html) documents that a single integer `--nodes` fixes the minimum and maximum node count, and that an ordinary feature OR can allow mixed features. Its bracketed matching-OR example constrains a job to one of several matching rack features; some operators and changeable-feature behavior differ by plugin. The [consumable resource reference](https://slurm.schedmd.com/cons_tres.html) explains how consumable resources affect allocation. These are primary documentation, not a claim that every pool maps directly to a Slurm feature or that this tool predicts a real scheduler.

For an approved pilot, check the installed scheduler version and local policy. Read-only inventory commands below are documented by [sinfo](https://slurm.schedmd.com/sinfo.html) and [scontrol](https://slurm.schedmd.com/scontrol.html), not executed on a cluster here. Use only permissions already granted; do not bypass private-data restrictions:

```sh
sinfo -N -o '%N %P %t %b %f %G'
scontrol show node
scontrol show partition
```

Distinguish active features (%b) from available features (%f), and deduplicate nodes listed in more than one partition. Review the approved node inventory against independent fabric and storage topology, workload software and accelerator requirements, current reservations, features, availability, exclusive-sharing rules and maintenance state. Confirm actual eligible capacity for each pool before building the JSON. This utility ignores topology plugins, licensing, partial resource sharing, node-level variations, reservations across time, power/cooling capacity, failover, priority, preemption, scheduling delays, and jobs that span pools. Even a valid witness may not be launched by the existing scheduler. Don't change features or partitions to match the synthetic input. In a separately approved pilot, validate allocation identity, actual rank and accelerator binding, numerical acceptance and rollback to the original policy through the normal change process. If actual outcomes differ, reconcile the model, not the scheduler by guesswork.

For procurement, document three candidate snapshots: normal capacity, one already reviewed service-loss scenario, and a planned maintenance window. Compare fixed simultaneous workload requirements under all three rather than adding all capacity estimates. Use the [overlapping failure-domain audit](/guides/overlapping-domain-placement-audit/) to derive loss scenarios for uniform job widths; use this mixed-width model only after reconciling remaining physical node membership. Neither model predicts the likelihood of an outage. For campaign timing, use the separate [ensemble deadline planner](/guides/ensemble-deadline-planner/); for real release-to-acceptance data, use the [admission timestamp audit](/guides/admission-timestamp-audit/). A feasibility witness is necessary but not sufficient for validated delivered scientific capacity.

Related: [HPC same-feature request qualification](/writing/slurm-static-feature-matching-or-placement/), [whole-node failure-domain sizing](/writing/size-hpc-capacity-by-failure-domain/), [schedulers](/library/themes/schedulers/), [architecture and procurement](/library/themes/architecture-procurement/).
