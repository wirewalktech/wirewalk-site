---
layout: post
title: "Evaluate storage engines by their latency curves"
seo_title: "Storage Engine Benchmarks: IOPS, Queue Depth and Tail Latency"
description: "Wirewalk Analysis argues for measuring latency-throughput curves across matched storage configurations, rather than buying an engine on its best random IOPS result."
summary: "Compare storage engines at a fixed service objective, workload mix and resource budget; inspect the entire saturation curve before selection."
date: "2026-12-24T08:02:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/storage-engine-latency-curves/
tags: [Storage, Ceph, Performance, Benchmarking, Procurement]
content_type: Opinion
domain: Storage and data platforms
---

**Opinion.** A storage engine should win procurement or an upgrade decision by meeting the workload's service objectives within a stated resource budget, not by setting the highest IOPS number at one concurrency. Queue-depth sweeps are useful precisely because they can make the ranking change. The next step is to translate those sweeps into an acceptance test that represents actual applications.

## What a recent Ceph experiment establishes

Ceph's [December 22 Crimson year-end report](https://ceph.io/en/news/blog/2026/crimson-year-end-2026-update/) compares its evolving SeaStore engine with BlueStore and a previous SeaStore run. In the project's three-node configuration, authors report 549,324 versus 244,513 IOPS for 4 KiB random reads at queue depth 32. At queue depth 64, they report random-write p99.9 of about 207 ms for SeaStore versus 1,317 ms for BlueStore. Those are distinct read and write experiments, not a mixed-workload result.

The comparison changes at larger request sizes. The project's 64 KiB random read results were constrained by its link, at about 2,792 MiB/s; for writes the new SeaStore result was 2,016 MiB/s, versus BlueStore's 2,410 MiB/s. It would be a mistake to call either engine universally faster.

There are important limits: the experiment used replicated RBD, four OSDs, a 25 GbE link, short runs, and disabled client caching and some background work. The baseline was collected weeks earlier and the memory controls of the two engines are not equivalent budgets. The performance numbers are project-reported, not independently reproduced. Our [evidence assessment](/signal/2026-12-21/#research-frontiers-ceph-crimson-seastore-year-end-performance-update) retains these limits. The associated [maintenance-release coverage](/signal/2026-12-21/#hpc-ai-news-ceph-maintenance-releases-address-rgw-authorization) is a separate security decision, not evidence for this benchmark.

## Compare at a meaningful point on the curve

For a transactional service or AI data pipeline, the useful independent variable is the offered workload. Run matched, bounded tests over a series of load levels, not merely the concurrency setting that produces the largest IOPS. Record achieved throughput, offered rate, error/retry counts, latency distributions and queue behavior together. Distinguish a closed-loop generator that issues the next operation after completion from an arrival-rate generator that keeps submitting requests as the system slows. Keep the measurement boundary and client counts explicit.

<figure class="lab-figure"><img src="/assets/diagrams/storage-engine-latency-curves.svg" alt="Two illustrative latency-versus-load curves for engines A and B crossed by a horizontal latency objective, marking the highest load each engine carries within the objective." width="960" height="460" loading="lazy" decoding="async"><figcaption><strong>Read the curve at the objective.</strong> The shapes are illustrative, not measured: the two dots are the loads to compare, and the engine with lower latency at light load is not the one that carries more within the objective.</figcaption></figure>

| Acceptance question | Required evidence |
| --- | --- |
| Can the storage sustain the intended application load? | Achieved throughput and latency distributions at representative request sizes, read/write mixes and offered rates. |
| Where does it saturate? | Queue growth, latency curve and resource use across load levels; identify an operating point below the latency ceiling. |
| What resources did it require? | Physical CPU, whole-service memory, drive fill, network utilization, replication or protection policy, and software versions. |
| Does the result survive normal service duties? | Repeat with supported caching, scrubbing, repair, and multi-tenant traffic as appropriate to the production configuration. |
| Does a different engine change durability or recovery? | Match acknowledgement and durability semantics, test supported failure and recovery procedures, and retain a rollback path. |

Use a nonproduction system with approved workload limits. Record trial durations and independent repeats. A p99.9 value is especially unhelpful if the sample count, observation window and variability are unknown; retain the distributions, not only a favorable percentile. A low-load service might prefer a different operating point from a bandwidth-oriented checkpoint system.

## Treat the engine and the workload as one decision

A procurement team should ask for the greatest sustained workload rate that meets the same durability, tail-latency and resource limits, not just a percentage improvement at peak. For an upgrade, first reproduce the incumbent, then compare the candidate with the same protection and resource constraints. If the engine changes several implementation details at once, do not attribute the whole gain to a single optimization.

For parallel file systems and GPU jobs, also measure the time from application submission to useful completion: the [parallel storage benchmark guide](/writing/ior-mdtest-parallel-storage/) covers a different but complementary layer, and [the checkpoint and restart guide](/writing/distributed-ai-checkpoint-storage-restart-testing/) addresses recovery. A storage engine's synthetic results are useful evidence about its behavior; the application-level acceptance record is the evidence that justifies the decision.

Related engineering method: [Qualify file-cache access hints before tuning HPC readers](/writing/hpc-posix-fadvise-read-cache-policy-qualification/).
