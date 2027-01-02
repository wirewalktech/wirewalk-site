---
layout: resource
title: "HPC overlapping failure-domain placement audit"
seo_title: "HPC Failure-Domain Calculator: Overlapping Power, Fabric and Placement Pools"
description: "Screen explicitly mapped overlapping power, fabric and cooling dependency outages against same-pool, whole-node HPC job capacity. Includes a tested offline Python tool and synthetic fixture."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable placement planning tool
permalink: /guides/overlapping-domain-placement-audit/
---

A procurement proposal that loses one physical rack at a time may still miss an upstream service dependency that spans several placement islands. Twelve surviving GPUs or nodes are not necessarily enough for three four-GPU or four-node jobs: survivors can be stranded in incompatible pools. The [original disjoint-domain capacity method](/writing/size-hpc-capacity-by-failure-domain/) is useful for a first pass. This tool extends it to **overlapping, explicitly mapped dependencies**, sets of simultaneous dependency losses, and whole-node grouping within an operator-defined placement pool.

Download the [Python audit](/assets/lab-tools/overlapping-domain-placement-audit.py) and [synthetic JSON fixture](/assets/lab-tools/overlapping-domain-fixture.json) (MIT [license](/assets/lab-tools/LICENSE.txt)). The tool is local-only Python 3, standard library; it makes no cluster or internet calls and does not configure equipment or schedule jobs. It computes a deterministic capacity bound under stated assumptions, not a failure probability or guarantee of operational availability.

## Define a qualified node inventory

The unit is **one complete eligible node** from a single homogeneous workload class: same required CPU, RAM, accelerator count and type, approved software and networking eligibility. A job requests `nodes_per_job` distinct whole nodes. Every node belongs to exactly one placement pool; all nodes in that pool are assumed interchangeable for that one job class. Jobs cannot span pools. Exclude quarantined, reserved, incompatible or otherwise unavailable nodes using `eligible: false` rather than pretending spare devices can be recombined. Review the approved workload's resource geometry first.

| Field | Meaning |
| --- | --- |
| `nodes_per_job` | Number of eligible whole nodes needed for one complete job |
| `required_groups` | Minimum number of such simultaneous jobs required in every admitted modeled scenario |
| `nodes[].id` | Unique physical inventory identifier; no duplicate alias for the same node |
| `nodes[].pool` | One disjoint placement island where all eligible nodes are interchangeable |
| `nodes[].eligible` | Boolean; the node is actually qualified and available in the normal model |
| `nodes[].dependencies` | Nonempty list of single-dependency loss labels, where loss of **any one** listed dependency makes the node unavailable |
| `scenarios[].id` | Unique label for an explicitly considered outage scenario |
| `scenarios[].failed_dependencies` | One or more known dependency labels lost simultaneously |

The dependency semantics are deliberately conservative. A dual-fed node does not automatically become unavailable when either feed fails, so do **not** list both individual feed IDs as required dependencies if either feed alone can sustain it. Model effective failed-service states only when established by the downstream dependency design, or represent the validated combined-loss mechanism as an explicitly documented scenario input. Redundant routes, changing power headroom, soft degradation, repair and conditional dependency logic are outside this simple model. Do not use these numbers to authorize breaker, coolant or fabric interruption. A qualified normal inventory should include necessary storage, key services, and admission readiness; separate tests must establish that any surviving service is actually sufficient.

## Test the same-pool capacity in each scenario

For each scenario, remove every otherwise eligible node whose mapped required dependencies intersect the failed set. For each pool divide survivors by requested job width and round down. Add complete groups across the disjoint pools. Stranded nodes are the sum of per-pool remainders. This is an exact count under the stated homogeneous whole-node interchangeable-pool assumptions, and an upper bound on feasible placement if other constraints bind. Normal operation is always evaluated, even if it is not in the scenario list. The overall result holds when any scenario fails the required count.

The supplied fixture uses three illustrative four-node islands, with two nodes per job and a three-job target. One upstream dependency affects the first three nodes of both islands A and B. The dependency names are placeholders rather than an electrical architecture or field observations. Run in a scratch directory containing the two downloaded files:

```console
$ python3 overlapping-domain-placement-audit.py overlapping-domain-fixture.json
```

The local synthetic run on January 1, 2027 returned these selected fields (exit status 1 is the modeled hold, not an execution failure):

| Scenario | Surviving whole nodes | Complete groups | Stranded nodes | Gate |
| --- | ---: | ---: | ---: | --- |
| normal | 12 | 6 | 0 | Fits |
| one-leaf | 8 | 4 | 0 | Fits |
| shared-power | 6 | 2 | 2 | Hold |
| two-dependency | 4 | 2 | 0 | Hold |

The six survivors after shared-power loss are split 1/1/4. Only the third island can place two complete two-node jobs. A simple total-nodes calculation would predict three simultaneous jobs and incorrectly clear the requirement. A redesign might move the shared dependency, change qualified pool geometry or revise the required concurrency. Re-run the model with an independently checked proposal and use an appropriate controlled validation rather than assuming a design remedy must work.

The audit reports normal inventory, eligible counts and each scenario's lost prequalified nodes, sorted pool counts, complete groups, largest surviving pool and stranded nodes. Exit status 0 means all supplied scenarios fit the model; 1 means at least one is a hold; 2 means malformed or invalid input. The tool requires known failure labels, unique node/scenario IDs, explicit dependencies, valid booleans and bounded input; it does not silently accept typographical unknowns. The local test suite ran 12 deterministic tests, including 250 seeded small-inventory checks against independent exhaustive disjoint-group enumeration for both normal and failed states. No hardware or cluster measurement is implied.

## Turn the screen into an RFP acceptance matrix

The [Slurm topology configuration documentation](https://slurm.schedmd.com/topology.conf.html) and [topology guide](https://slurm.schedmd.com/topology.html), official source reviewed January 1, 2027, describe how topology information may be used in job allocation. This model is **not** a reproduction of a Slurm topology plugin or its specific placement constraints. Confirm the installed release, actual plugin/configuration and upgrade boundaries. Similar care is required with any scheduler. A pool in this tool is a reader-defined admission boundary, not the name of a Slurm partition/switch/block or its automatically inferred capability.

1. Ask the provider to submit an authoritative per-node dependency and pool manifest, with a dated definition of eligibility and an approved workload geometry, rather than a single rack-level node count. Audit duplicates and shared upstream risks. Agree combined loss cases and explicitly decline untested ones.
2. Run the arithmetic screen for the offered architecture. Require a separate evidence item for every gate. Hold offers that fail a required scenario; demand transparent assumptions when a scenario fits.
3. On an approved staging or maintenance rehearsal, confirm the eligible node inventory and admission constraints through the supported installed scheduler interface. Trial the target workload with physical changes simulated safely or coordinated by authorized facility staff. Record job placement and rank geometry, collective or application performance, correctness, storage access and error counters. Do not pull live cables, force-power devices or bypass policy to validate a scenario.
4. Record restore-to-service separately. The capacity count says nothing about failure detection time, interrupted jobs, checkpoint restart, congestion, power-transient response, cooling service, automatic recovery or queue delay. Test those independently and retain all failed results. Requalify when topology, dependencies, software, node type or workload changes.

Related: [GPU rack power feed failure domains](/writing/gpu-rack-power-feed-failure-domains/), [capacity by surviving failure domains](/writing/size-hpc-capacity-by-failure-domain/), [HPC ensemble deadline planner](/guides/ensemble-deadline-planner/) and [benchmark evidence integrity](/guides/benchmark-evidence-integrity/).

For simultaneous jobs with unequal node widths or different eligible pools, use the separate [HPC mixed-job placement feasibility gate](/guides/mixed-job-placement-gate/). Its bounded exact search uses a fixed qualified inventory snapshot; do not sum unlike workload groups from the uniform-width model.
