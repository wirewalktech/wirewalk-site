---
layout: post
title: "Validate homogeneous Slurm node-feature cohorts with matching OR"
seo_title: "Slurm Matching OR Constraints: Validate Homogeneous HPC Allocations"
description: "Distinguish ordinary and matching OR feature constraints, audit Slurm active and available node features, and independently qualify homogeneous HPC job placement."
summary: "An exhaustive fictional node inventory shows why a request for suitable nodes differs from a request for nodes that share one suitable feature."
date: "2027-01-01T20:36:14-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/slurm-static-feature-matching-or-placement/
tags: [HPC, Slurm, Scheduling, Node Features, Placement, Cluster Architecture, Reproducibility]
content_type: Technical guide
domain: HPC scheduling and resource management
reference_topics: [schedulers, provisioning, hardware, benchmarking, reliability]
---

A mixed-generation HPC cluster might contain several individually qualified hardware classes. An application that runs correctly on either class does not necessarily scale predictably when one tightly coupled MPI job receives a mixture. The slowest rank may determine collective progress, different architecture-specific libraries may be loaded, or the test environment may no longer match the reported benchmark.

A Slurm node-feature constraint can admit a suitable class, but the syntax expressing that each node has at least one acceptable feature differs from the syntax requesting that the allocation has one acceptable feature in common. This article targets that narrow placement decision, not priority, fair share or topology scheduling. The sources are [Slurm 24.11.5 sbatch](https://manpages.debian.org/trixie/slurm-client/sbatch.1.en.html), [sinfo](https://manpages.debian.org/trixie/slurm-client/sinfo.1.en.html), [scontrol](https://manpages.debian.org/trixie/slurm-client/scontrol.1.en.html) and [srun](https://manpages.debian.org/trixie/slurm-client/srun.1.en.html) as packaged by Debian trixie. The fixture below executes a small static inventory enumeration; no Slurm controller, cluster node or actual job placement was exercised.

## Read the feature request as a set relation

Slurm administrators assign feature labels to nodes. A requesting user may use the --constraint flag to require designated features. For static features with no changeable feature in the expression, the documented ordinary OR operator allows one allocated node to satisfy one branch and another node to satisfy a different branch.

By contrast, matching OR encloses alternatives in square brackets and lets an allocation use one alternative shared by all assigned nodes. AND requires all specified features; it does not mean different nodes may separately supply the features. Node-count constraints and heterogeneous jobs address different use cases. Do not substitute these for matching OR without reviewing the version-specific syntax and intended resource model.

For fictional static administrator labels gen_a and gen_b, consider:

| Job constraint | Meaning under the specified static-feature model |
| --- | --- |
| gen_a | Every node must be labeled gen_a. |
| gen_a OR gen_b, written gen_a\|gen_b | Every node has at least one accepted label, potentially a different label from its peers. |
| [gen_a\|gen_b] | The allocation must share gen_a or share gen_b across all nodes. |
| gen_a AND another feature, written gen_a&feature_x | Every node must satisfy both requirements. |

Matching OR is a property of the requested features, not a proof that all physical attributes or node software are identical. If both generations were assigned a shared generic feature, a request for that feature would not differentiate them. Labels can also overlap deliberately or accidentally. Site owners should document the actual meaning of each label, how it is validated, and which hardware/software signatures must agree for a particular application.

Slurm 24.11.5 separately documents changeable features defined by NodeFeatures plugins. If an expression contains a changeable feature, OR expressions are automatically treated as matching OR under the documented behavior. Such configurations may change active state through the relevant plugin and reboot mechanism. Slurm 24.11.5 explicitly does not support square-bracket expressions with the helpers NodeFeatures plugin, regardless of whether the requested labels are static. The bracketed examples here exclude that plugin as well as changeable features. Identify the actual plugin and state model before interpreting eligibility; on a helpers configuration, the documented unbracketed OR with at least one changeable feature is a different matching-OR mechanism, not a reason to change a live node feature. Do not directly update feature labels, invoke a reboot or change a node configuration in order to reproduce an editorial example.

## Verify the distinction in a fictional inventory

Five fictional nodes have mutually exclusive labels. Enumerate all two-node and three-node combinations. Ordinary OR permits any combination composed entirely of class A and B nodes. Matching OR requires a nonempty intersection of their acceptable labels. The fixture intentionally ignores actual Slurm scheduling policy, availability, node states, resource requests, affinity, topology, reservations and account constraints.

Save as feature-matrix.py and run using Python. The test includes a mixed-class negative control and a homogeneous positive control.

```python
import itertools
# Fictional static features: no changeable feature, no topology plugin.
active = {
    "n1": {"gen_a"}, "n2": {"gen_a"},
    "n3": {"gen_b"}, "n4": {"gen_b"},
    "n5": {"gen_c"},
}
acceptable = {"gen_a", "gen_b"}
def plain_or(nodes):
    return all(bool(active[n] & acceptable) for n in nodes)
def matching_or(nodes):
    common = set(acceptable)
    for n in nodes:
        common &= active[n]
    return bool(common)

for count in (2, 3):
    chosen = list(itertools.combinations(active, count))
    ordinary = [ns for ns in chosen if plain_or(ns)]
    uniform = [ns for ns in chosen if matching_or(ns)]
    print(f"nodes={count}: plain_or={len(ordinary)} matching_or={len(uniform)}")
    if count == 2:
        assert len(ordinary) == 6 and len(uniform) == 2
    else:
        assert len(ordinary) == 4 and len(uniform) == 0
print("mixed two-node control rejected:", not matching_or(("n1","n3")))
assert plain_or(("n1","n3")) and not matching_or(("n1","n3"))
print("uniform two-node control accepted:", matching_or(("n1","n2")))
assert matching_or(("n1","n2"))
```

Actual local execution on January 1, 2027:

```console
$ python --version; python feature-matrix.py
Python 3.12.16
nodes=2: plain_or=6 matching_or=2
nodes=3: plain_or=4 matching_or=0
mixed two-node control rejected: True
uniform two-node control accepted: True
```

There are six eligible two-node combinations for ordinary OR because four acceptable nodes may be chosen two at a time. Only two combinations share one of the specified labels. No three-node allocation can be homogeneous according to this fictional inventory, even though four three-node mixtures meet ordinary OR. These are combinatorial results, not a measured scheduling rate or a predicted queue wait.

The capacity implication can be important. If the intended workload requires a shared CPU or network cohort, the apparent total count of acceptable nodes may considerably overstate its maximum job size. Conversely, if the application is demonstrably tolerant of mixed nodes, the narrower matching constraint could reduce otherwise useful capacity. The choice should follow an accepted scientific and performance envelope, not an arbitrary preference for matching labels.

## Audit scheduler configuration without changing it

On the intended scheduler version, use an authorized read-only client. Inspect actual active and available features, node health/state, partition membership and any site-approved feature plugin configuration. The sinfo %b and %f output fields denote currently active and available feature information respectively. Neither indicates that an arbitrary job is eligible for the node. For static-feature cohorts the two descriptions should be interpretable against the site inventory; dynamic features require additional lifecycle evidence.

```bash
sinfo --version
sinfo -N -h -o '%N|%P|%t|%b|%f'
```

The node list, partition and state columns help identify the relevant cohort before a test. A node may appear multiple times where it belongs to multiple partitions; deduplicate node identities before calculating cohort capacity. Retain timestamped records and compare the administrator's authoritative inventory. A label named GPU generation does not itself allocate GPUs, prove an executable device, certify the plugin mapping, or supersede GRES and other resource requirements.

For a reserved staging partition, obtain approval for an allocation using the actual static labels and a bounded time limit. For example, the difference in job requests is expressed by:

```bash
# Fictional feature labels; use only an approved staging allocation.
# Mixed acceptable classes allowed:
# sbatch --nodes=2 --constraint='gen_a|gen_b' ... job.sh
# One shared acceptable label required:
# sbatch --nodes=2 --constraint='[gen_a|gen_b]' ... job.sh
```

The ellipses indicate omitted site-account, partition, CPU, memory, time and other requirements; these lines are not executable submissions. Translate the actual request into a reviewed job script and include the site's required resource specifications and scheduler reservation. Quote the constraint in the shell so special characters are not interpreted as shell alternation or pathname expansion.

## Independently verify the granted allocation

Inside a granted staging allocation, inspect actual assigned nodes, then run a small approved probe on exactly one task per node. This can identify a gross mismatch or missed node before starting the expensive MPI test.

```bash
: "${SLURM_JOB_ID:?Run inside the approved allocation}"
: "${SLURM_JOB_NODELIST:?Missing allocation node list}"
: "${SLURM_JOB_NUM_NODES:?Missing allocation node count}"
scontrol show job "$SLURM_JOB_ID"
scontrol show hostnames "$SLURM_JOB_NODELIST"
srun --nodes="$SLURM_JOB_NUM_NODES" --ntasks="$SLURM_JOB_NUM_NODES" \
     --ntasks-per-node=1 --label bash -c 'hostname; uname -m; lscpu'
```

Retain unique node IDs and compare the number probed with the expected allocation. Capture and compare the specific hardware and software signatures needed by the application, not the entirety of lscpu line-by-line: hostname or topology identifiers may differ harmlessly. For accelerators or fabric-sensitive workloads, add provider-specific visible device, driver, link and compute cohort checks within the authorized job. Do not invent device details from the label. Then run a known-answer small scientific or collective workload on the admitted group, verifying its result against the intended numerical tolerance.

A correct performance comparison records actual cohort, node count, placement, executable/library configuration, input and result correctness. If ordinary OR sometimes grants a mixture, compare it as a separately labeled configuration, not as though both sides were measured on identical hardware. If matching OR admits unsuitable nodes because labels are inaccurate, stop candidate promotion and resolve inventory with the scheduler administrators.

Before a major procurement or rolling cluster retrofit, consider the largest guaranteed homogeneous allocation under target label definitions and actual availability rather than the sum of nominal nodes. On failed admission, retain the earlier validated request and configuration; do not modify shared feature state without coordination. Repeat after reimaging, adding node classes or changing feature plugins. A scheduler constraint states an intended requirement: a valid result and independent node evidence establish whether it was achieved.

Primary references: [Slurm 24.11.5 sbatch](https://manpages.debian.org/trixie/slurm-client/sbatch.1.en.html), [sinfo](https://manpages.debian.org/trixie/slurm-client/sinfo.1.en.html), [scontrol](https://manpages.debian.org/trixie/slurm-client/scontrol.1.en.html), and [srun](https://manpages.debian.org/trixie/slurm-client/srun.1.en.html); reviewed January 1, 2027.

Read next: [Slurm leaf-switch allocation qualification](/writing/slurm-tree-leaf-switch-allocation-qualification/), [Slurm heterogeneous component placement](/writing/slurm-heterogeneous-job-component-placement/), [HPC CPU and memory placement](/writing/hpc-cgroup-cpuset-effective-placement-acceptance/).
