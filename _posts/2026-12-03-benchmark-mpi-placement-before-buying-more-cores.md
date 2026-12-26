---
layout: post
title: "Benchmark MPI placement before buying more CPU cores"
seo_title: "HPC Procurement: Test MPI Rank Placement Before Buying More Cores"
description: "Wirewalk Analysis uses a HoreKa 2 OpenFOAM study to make the case for testing MPI rank placement, mesh decomposition, and node-hours before procuring HPC capacity."
summary: "A solver can finish faster with fewer MPI ranks per node. Make rank count, cache placement, and decomposition part of a fair cluster acceptance test."
date: "2026-12-03T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/benchmark-mpi-placement-before-buying-more-cores/
tags: [HPC, Networking]
---

**Opinion.** Require MPI placement tests before signing off on a CPU cluster for tightly coupled simulation. A bid comparison built from one rank per physical core can reward the wrong configuration. It can also leave a cluster underperforming for years if the initial launch policy becomes the default for every user.

## What HoreKa 2 measured

In a [December preprint](https://arxiv.org/abs/2612.03357), Gregor Olenik tested the OpenFOAM occDrivAer external-aerodynamics case on dual-socket AMD EPYC 9655 nodes at Karlsruhe's [HoreKa 2](https://stage.scc.kit.edu/en/aboutus/news/19252.php). At 32 nodes, the author reports 2.1–2.7 times the throughput of full-core packing when using fewer MPI ranks and spreading them across the L3 cache slices. In a separate software-track comparison, changing the mesh decomposition shifted the scaling behavior and made full occupancy useful again. The [Signal research coverage](/signal/2026-11-30/#research-frontiers) records the baseline and evidence limits.

The magnitude comes from one case on one system. The procurement lesson is broader: the winning rank count can depend on where ranks run and how the mesh is partitioned. A faster result from a changed partitioner answers a different question from a faster result using only placement.

## Separate the two decisions in the benchmark

Start with a fixed mesh, solver build, convergence criterion and decomposition method. At each candidate node count, compare full-core placement with reduced rank counts and topology-aware placement across cache groups, sockets and NUMA domains. Record the actual CPU sets and NUMA locations the launcher used. An allocation request and a verified binding map are different pieces of evidence.

Next, let each platform use a supported decomposition strategy. Record partition imbalance, the communication pattern and convergence so that the effect of changing the partitioner remains visible. Report both sets of results. Buyers need to know what the existing application can deliver on day one and what additional performance takes engineering work.

<figure class="lab-figure"><img src="/assets/diagrams/benchmark-mpi-placement-before-buying-more-cores.svg" alt="Two benchmark tracks side by side with what each one answers: placement varied with everything else fixed, and decomposition allowed to change per platform." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>Two tracks, two answers.</strong> Read each row left to right: what is held fixed or allowed to change, then the question that track answers.</figcaption></figure>

## Score useful work and resource cost

Publish elapsed time to the same convergence target, iterations, and node-hours for each run. Add energy per completed case if suitable metering is available. For a job that owns the entire node, unused cores still belong in the resource bill. A sparse rank layout earns its place when it saves node-hours, improves deadline performance, or frees enough shared capacity under an isolation policy that can actually be supported.

Give operators a reproducible launch recipe for each validated case, including its scheduler resources, rank binding and partitioner options. Keep a conservative default for jobs outside the test envelope. When the next CPU generation arrives, rerun the same matrix before copying the old tuning assumptions to the new hardware.
