---
layout: post
title: "Size HPC capacity by surviving failure domains, not spare GPU totals"
seo_title: "HPC Capacity Planning: Failure Domains and Contiguous GPU Groups"
description: "Model rack and fabric-domain losses, group placement constraints, eligible GPUs, and the capacity left for large parallel jobs."
summary: "Make the largest eligible job and simultaneous group count visible in normal and degraded cluster states."
date: "2026-12-26T12:05:00-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/size-hpc-capacity-by-failure-domain/
tags: [HPC, GPU, Networking, Capacity, Resilience, Architecture]
content_type: Architecture decision guide
domain: Cluster architecture
---

A purchaser can order spare GPUs and still lose the ability to launch the largest job when one fault domain goes away. The important number is not simply surviving accelerators. It is surviving accelerator groups that satisfy the application's placement, accelerator type, rank density, memory, fabric and licensing constraints. A scheduler may report many idle devices without any eligible allocation of the required geometry.

Use this method during architecture selection and acceptance. It intentionally models capacity, not failure probabilities or guaranteed failover time. It complements [rehearsing cluster operations before delivery](/writing/rehearse-gpu-cluster-operations-before-delivery/) and [MPI placement benchmarking](/writing/benchmark-mpi-placement-before-buying-more-cores/).

## Inventory domains by actual dependencies

A domain label needs a definition: a rack sharing an upstream power or coolant system; a set of nodes behind a leaf; a scale-up island with a defined accelerator interconnect; or a set of devices requiring the same service or firmware. These domains may overlap. One GPU can depend on a leaf, a cooling distribution system and its local chassis. Do not collapse overlapping risks into an assumption of independent failure probabilities.

For each workload class, identify the smallest allocatable group, whether groups may span domains, and whether a group may cross a link with the same qualified performance. Include CPU, RAM, local storage and license constraints. A job needing twelve homogeneous units in a single domain cannot accept sixteen mixed accelerators across incompatible nodes without separate qualification. Confirm with the application owner; some workloads are explicitly tolerant of cross-domain placement.

Track commissioned, eligible, withheld, allocated and lost units separately. A powered but quarantined node is not eligible. Shared hot spares that cannot be placed in a useful group do not satisfy the workload.

## Start with a deliberately simple model

The [downloadable planning utility](/assets/lab-tools/fleet-acceptance-planning.py) computes an upper bound on simultaneous groups when each group must be wholly within one of several disjoint domains and all units are otherwise identical. For a width g, each domain of size u contributes floor(u/g) groups. Under a domain loss, remove it and repeat. The code does not account for whole-node boundaries, fragmentation inside domains or shared bottlenecks.

The following command was executed using an entirely modeled three-domain inventory. Units may be GPUs or identical eligible nodes; use one consistent unit.

```console
$ python3 fleet-acceptance-planning.py domains --width 12 --domain A=16 --domain B=16 --domain C=8
lost_domain,eligible_units,complete_groups,max_single_domain_units
none,40,2,16
A,24,1,16
B,24,1,16
C,32,2,16
```

The 40 installed units support at most two groups, not three, under the placement rule. Losing A leaves 24 units but only one group. If the objective is two simultaneous 12-unit jobs after losing any domain, this design fails the arithmetic screen. Simply increasing the smallest domain to 12 yields a group in each domain; the remaining two could support two groups after any single loss. That is a design candidate, not a performance or reliability conclusion. Validate power, storage, network and scheduling behavior before treating it as accepted.

<figure class="lab-figure"><img src="/assets/diagrams/hpc-domain-placement-capacity.svg" alt="Three disjoint domains support two modeled groups normally, but one after losing A." width="960" height="366" loading="lazy" decoding="async" style="max-width:100%;height:auto"><figcaption>Conceptual grouping model; physical topology and eligibility still require measurement.</figcaption></figure>

## Translate the architecture to a scheduler contract

The [Slurm topology guide](https://slurm.schedmd.com/topology.html) documents its tree-topology allocation behavior: the plugin searches for a sufficiently large portion of the hierarchy using available resources. That is not a promise that every requested placement will be attainable, or that job failure will be automatically recovered. Confirm installed-release topology support, resource type declarations and policy with the actual cluster configuration; no daemon changes are required for the model.

Record the following per proposed fault scenario:

| Evidence | Required representation |
| --- | --- |
| Allocation | Required nodes and devices per node, placement domain and largest achievable group |
| Communication | Expected paths and rail availability; measured collective/application performance |
| Storage | Surviving client paths, namespace and restart readiness |
| Admission | Scheduler can submit, place and finish the approved workload with unhealthy resources excluded |
| Recovery | Evidence that affected resources return to service only after verification |

Test the scenarios on isolated staging allocations or through approved maintenance rehearsals. Do not pull production cables or disable power/cooling services to validate a paper design. For an overlapping failure case, expand the manifest to name exactly which units are affected, and recompute eligible groups from the surviving topology. Real scheduling inventory can require a constrained placement solver rather than the simple arithmetic.

## Set a useful buying gate

Ask bidders to demonstrate the defined normal and degraded workload envelope under the same application criteria. Insist on showing the largest supported group as well as aggregate eligible capacity. Distinguish an inability to schedule from a job that schedules but runs outside the required latency or performance envelope. Keep restoration time and service availability separately measured: surviving group count alone cannot tell you either.

Where domains contain heterogeneous nodes, measure eligibility by class and do not count the same physical units twice when estimating simultaneous classes. A demand matrix is more useful than a single fleet-wide percentage. The small utility was tested offline for domain loss and invalid widths, not against a physical topology. The acceptance gate is the scheduler-plus-workload demonstration, with the modeled calculation as a procurement aid.

[More in the HPC engineering field library](/guides/engineering-field-library/#acceptance).

Model the associated physical replacement inventory with the [spare compatibility and service-case audit](/guides/spare-compatibility-audit/); coverage of service scenarios is separate from installed usable capacity.
