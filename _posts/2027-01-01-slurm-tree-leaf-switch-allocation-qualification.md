---
layout: post
title: "Qualify Slurm tree topology placement before enforcing leaf-switch preferences"
seo_title: "Slurm topology/tree Leaf-Switch Placement and Queue Wait Testing"
description: "Audit Slurm 26.11 tree topology against physical leaf membership, test switch-count preferences and compare queue delay with validated parallel job completion."
summary: "Separate the scheduler's topology map and finite switch wait policy from actual fabric performance and completed workload time."
date: "2027-01-01T15:28:37-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/slurm-tree-leaf-switch-allocation-qualification/
tags: [Slurm, Scheduling, Topology, HPC, InfiniBand, Ethernet, MPI]
content_type: Technical guide
domain: HPC topology-aware scheduling
reference_topics: [schedulers, networking, parallel-programming, benchmarking, architecture-procurement]
---

A fabric topology can be perfectly functional yet the scheduler may allocate a communication-heavy parallel job across more leaf switches than necessary. Conversely, waiting for an ideal compact placement can delay scientific work longer than the saved communication time. Topology-aware scheduling is therefore both a physical mapping problem and a policy optimization, not a recommendation to demand one switch for every MPI workload.

This runbook uses SchedMD's [Slurm 26.11 documentation](https://slurm.schedmd.com/), specifically the [Topology Guide](https://slurm.schedmd.com/topology.html), [topology.conf reference](https://slurm.schedmd.com/topology.conf.html), [sbatch option reference](https://slurm.schedmd.com/sbatch.html) and [scontrol manual](https://slurm.schedmd.com/scontrol.html), reviewed January 1, 2027. The scope is a conventional tree-mode logical topology with single leaf attachment, not a dragonfly, torus, block topology or multi-rail connectivity model. The commands are proposed for authorized isolated staging; no Slurm job, controller operation or fabric benchmark was run. The local model verifies a simplified static placement bound only.

## Treat the topology description as an allocation model

The `topology/tree` plugin represents switches and the compute nodes connected to them. The documented allocation strategy prefers a low-level switch whose underlying resources can satisfy a request, with best-fit selection inside the available fabric. This is an optimization over the scheduler's available resources; it does not promise a particular node list, an exclusive switch or measured performance.

For a simple single-fabric qualification, independently derive a node-to-leaf mapping from the commissioned physical inventory and authorized switch-side records. Compare that to the scheduler's running topology. The primary topology name and node identifiers must agree across records. A hostname and a switch label matching a naming convention do not prove the actual port or physical rail. Review active node weights and topology parameters too: the Topology Guide notes that configured node weights can override topology-based resource selection and optional topology behavior changes placement conditions.

Consider this invented 12-node allocation hierarchy:

```text
root
├── leaf-a   qa01 qa02 qa03 qa04
├── leaf-b   qa05 qa06 qa07 qa08
└── leaf-c   qa09 qa10 qa11 qa12
```

One leaf contains four nodes; the root joins three logical domains. For this deliberately flat-upward tree model, the leaf that has capacity for all four nodes can accommodate a compact four-node job, if all four are currently eligible. This is not a Clos cable design or an assumption that the full physical fabric has only one upper-tier switch.

An offline staging configuration for an otherwise qualified and isolated 26.11 controller, where the legacy topology.conf format is in use, can describe this simple relationship as:

```text
SwitchName=root Switches=leaf-a,leaf-b,leaf-c
SwitchName=leaf-a Nodes=qa[01-04]
SwitchName=leaf-b Nodes=qa[05-08]
SwitchName=leaf-c Nodes=qa[09-12]
```

The tree plugin depends on the consumable TRES selection plugin. If using a topology.yaml deployment, the topology.conf file is ignored; the partition can use a named topology, selected through its configuration. Do not copy this fragment into a running scheduler. Generate the appropriate release-specific staging configuration, include all intended nodes and validate topology syntax in the isolated controller before any general rollout. Check physical network segments carefully: a missing common parent can prevent jobs spanning otherwise idle nodes under normal tree constraints. Do not invent logical links just to make jobs schedulable.

The 26.11 reference documents `LinkSpeed` as an unused input for the tree selection logic. Setting it to a port's nominal speed does not implement live congestion-based or bandwidth-aware scheduling. A scheduler tree also does not replace physical acceptance tests for link integrity, oversubscription, routing or fabric health.

## Check the controller's effective view

Start with the live configuration of the approved test controller:

```bash
scontrol version
scontrol show config
scontrol show partition qualification
scontrol show topology
```

Here `qualification` is an illustrative test partition name, not a claim that a public site offers one. In a multiple-topology deployment, use the documented `scontrol show topology <topology_name>` selection and inspect the running topology configuration emitted by `scontrol show topoconf` where supported. Retain the exact controller version, selection plugin, actual relevant topology name, partition node list and constraints, and each leaf's membership. Where permissions limit visibility, obtain an approved readout rather than attempting to bypass policy. Remove private hostnames from externally published evidence.

Review the independently collected map for each node. Hold the release if the node inventory is incomplete or a leaf mapping is wrong. A scheduler may support dynamic topology membership and unusual multiple-parent arrangements; this simplified audit assumes exactly one leaf per node, so configurations outside that contract need a separate test.

In a test job, record the node roster independently of the topology addresses. The latter are scheduler-provided labels, useful as cross-checks but not as proof of physical paths. The Slurm guide says that when multiple topologies exist the exported topology address variables refer to the default topology, so compare the job against its effective partition topology rather than assuming those variables identify the selected one.

A job that is already running on an authorized allocation can capture one row per allocated node:

```bash
scontrol show job "$SLURM_JOB_ID"
scontrol show hostnames "$SLURM_JOB_NODELIST"
srun --ntasks="$SLURM_JOB_NUM_NODES" --ntasks-per-node=1 \
  bash -c 'printf "%s %s %s\n" "${SLURMD_NODENAME:-unknown}" \
    "${SLURM_TOPOLOGY_ADDR:-unavailable}" "${SLURM_TOPOLOGY_ADDR_PATTERN:-unavailable}"'
```

Use consistent job records to correlate the node names, selected topology and allocation policy. Empty topology metadata is not confirmation of compact placement.

## Exercise the wait policy, not just the topology parser

The `--switches=<count>[@max-time]` option expresses a desired upper limit on leaf-switch count under tree topology. In the documented finite-wait case, a broader eligible allocation may proceed after the specified wait expires. The administrator can also cap waiting through the scheduler's `max_switch_wait` parameter. Do not describe this request as a permanent isolation or strict-placement guarantee. Do not use `--spread-job` for the compact-placement variant because the 26.11 sbatch manual states that it disables the tree optimization.

After separately obtaining permission for bounded test submissions, create paired cases in the isolated qualification partition:

1. Request four equal nodes without an explicit switch preference, capture actual placement and measure job launch, execution and correctness.
2. Use the same verified script with one desired leaf and a finite example preference of 60 seconds, represented by the command-line syntax `--switches=1@1:00`. Choose the real wait from the expected workload savings and scheduling policy, not this arbitrary example.
3. Under staging-only controlled occupancy, create a test snapshot where the four candidate nodes are split across two leaves; verify that the scheduler does not falsely identify this as one leaf. Observe what happens after the allowed wait if all other admission conditions permit that placement.
4. Arrange a genuinely available compact allocation and verify the chosen job's resulting node list. Record unexpected starts, delay, task mapping and numerical or application output.

A read-only estimate can be obtained from the selected release's documented `sbatch --test-only` mode before actual tests:

```bash
sbatch --test-only -p qualification -N4 --switches=1@1:00 validated-job.sh
```

The estimate is based on current scheduler state, not execution evidence; it can change before a real submission. Use the same approved account, proper resource requests and time limits in both variants. Never dismantle real jobs to manufacture the test occupancy. A small MPI collective with correctness checks can establish whether node selection matters for that traffic; a real scientific or training workload is the subsequent gate.

## Validate the static lower bound offline

A simplified capacity model can reject an impossible single-leaf expectation before submitting tests. It counts nodes eligible from a snapshot, assuming homogeneous nodes, exclusive use and one leaf per node. It ignores scheduling priority, reservations, GPUs per node, placement details and physical link contention.

```python
def minimum_leaves(expected, leaf, eligible, demand):
    if demand <= 0 or set(leaf) != set(expected):
        raise ValueError("invalid geometry")
    if not set(eligible) <= set(expected):
        raise ValueError("unmapped eligible node")
    from collections import Counter
    capacity = sorted(Counter(leaf[n] for n in set(eligible)).values(),
                      reverse=True)
    remaining = demand
    for count, available in enumerate(capacity, 1):
        remaining -= available
        if remaining <= 0:
            return count
    return None

nodes = {f"qa{i:02}" for i in range(1, 13)}
leaves = {n: (int(n[2:])-1)//4 for n in nodes}
assert minimum_leaves(nodes, leaves, nodes, 4) == 1
assert minimum_leaves(nodes, leaves, {"qa01","qa02","qa05","qa06"}, 4) == 2
assert minimum_leaves(nodes, leaves, {"qa01","qa02","qa03"}, 4) is None
try:
    minimum_leaves(nodes, {n: l for n,l in leaves.items() if n!="qa12"}, nodes, 4)
    raise AssertionError("incomplete inventory accepted")
except ValueError:
    pass
print("compact=1 split=2 insufficient=None; incomplete map rejected")
```

The local synthetic calculation produced the stated output. The sorted-capacity subtraction yields a mathematical lower bound within its assumptions; it is not a replay of Slurm's scheduling algorithm and not a placement guarantee. For a real scheduler job, eligible means satisfying all effective resource shape and policy constraints, not simply a node shown as idle.

## Prefer accepted work over cosmetic compactness

Compare submit-to-start delay, run time, transfer or collective behavior, accepted output, allocation cost and whole-job completion. Include unsuccessful or expired test attempts. The compact variant should earn its extra wait by improving useful workload outcome. A topology map that differs from the independent physical inventory is a configuration defect even if one test job completes rapidly. A correct map with no measurable benefit is not evidence of a fabric defect; it may mean the workload was not communication-sensitive or congestion differed between trials.

For production adoption, stage the reviewed mapping and policy under the existing scheduler release procedure; preserve the previous version and know how its running topology can be restored. Validate configuration and capacity in the isolated controller, run the accepted job suite, and roll back the candidate if allocation eligibility or correctness regresses. Do not change a live partition's topology or controller state solely to clear one waiting job. Related: [Slurm pending-job causal chains](/writing/slurm-pending-job-causal-chain-explain/), [MPI placement benchmarking](/writing/benchmark-mpi-placement-before-buying-more-cores/) and [MPI multi-generation fabric qualification](/writing/mpi-mixed-generation-fabrics/).

Related engineering method: [Validate homogeneous Slurm node-feature cohorts with matching OR](/writing/slurm-static-feature-matching-or-placement/).
