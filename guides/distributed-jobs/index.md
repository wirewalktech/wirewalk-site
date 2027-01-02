---
layout: resource
title: Distributed jobs hang or scale poorly
seo_title: Distributed jobs hang or scale poorly
description: Work through launch, rank placement, communication paths and concurrent fabric behavior for MPI and NVIDIA GPU jobs.
parent_url: /guides/
parent_title: Problem guides
nav_section: guides
eyebrow: Start with the problem
---

## Start with one question

For performance and acceptance beyond communication, follow the [GPU benchmarking and troubleshooting guide](/guides/gpu-benchmarking/).

Can every intended rank launch, and does the same small job behave differently when the node list, GPU placement or physical rail changes? Keep those changes separate.

## A useful route through the evidence

1. **[Establish where progress stops](/writing/slurm-distributed-job-hangs-launch-ranks-fabric/)** — A rank that never launches and a rank stuck inside a collective call need different evidence.
2. **[Test from the lower layers upward](/writing/mpi-layered-test-methodology/)** — Use a bounded allocation and compare equivalent endpoints before changing the application.
3. **[Prove the communication path](/writing/ucx-transport-gpu-memory-debugging/)** — A device in inventory does not prove that ranks selected its transport or used GPU memory directly.
4. **[Interpret collective results](/writing/nccl-tests-collective-bandwidth/)** — Retain message size, node placement and the meaning of each bandwidth column.
5. **[Check the second rail](/writing/mpi-multirail-multileg/)** — Use hardware-counter deltas to distinguish a configured rail from one carrying the workload.

## Keep the first experiment small

Use a bounded test allocation or agreed maintenance window. Save the exact workload, node selection, software and configuration before changing one variable. A repeatable result from a small test is more useful than a large run whose conditions cannot be reconstructed.

[Download the benchmark run record](/assets/lab-tools/benchmark-manifest.json) and [acceptance checklist](/assets/lab-tools/acceptance-checklist.csv). The manifest is an illustrative starting template; fill in actual identities and criteria before using it as evidence.

## See how the investigation could look

[Read the related illustrative lab scenario](/investigations/gpu-rail-matching/). It explains the hypotheses, evidence and decision points without claiming a customer result.

[Explore the relevant service](/services/infiniband-roce-diagnostics/), [see sample deliverables](/samples/) or [read how procurement works](/procurement/). You can use the guides and tools without starting an engagement.

For multi-site services, [design federated HPC allocations and placement records](/writing/share-hpc-allocation-budgets-keep-placement-specific/).

[Explore more practical checks in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).

For normal and degraded path budgets, use the offline [HPC fabric route capacity audit](/guides/fabric-route-capacity-audit/) before staging the matched workload and fault-recovery tests.

For one-dimensional scientific array shards, check the declared output ownership and input dependencies with the offline [partition ownership and halo audit](/guides/partition-ownership-audit/) before comparing performance.

For a multistage scientific workflow, use the [workflow critical path and deadline audit](/guides/workflow-critical-path-audit/) to distinguish dependency-imposed completion time from resource or scheduler delay.

For cross-node timing evidence, use the [cross-clock interval audit](/guides/clock-interval-audit/) with independently reviewed calibration and capture bounds before claiming that a pair of events satisfies a latency requirement.
