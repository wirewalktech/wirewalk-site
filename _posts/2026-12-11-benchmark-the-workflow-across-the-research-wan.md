---
layout: post
title: "Benchmark the workflow across the research WAN"
seo_title: "Research WAN Acceptance Tests for Remote HPC Workflows"
description: "Wirewalk Analysis proposes end-to-end WAN acceptance tests for staged HPC data and multi-site GPU training using actual jobs and competing traffic."
summary: "Translate a fast research link into a measured time to usable data or a validated training result."
date: "2026-12-11T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/benchmark-the-workflow-across-the-research-wan/
tags: [HPC, Networking, Storage, Benchmarking]
---

**Opinion.** A research WAN upgrade should be accepted against the time it takes to get a usable result. Use separate targets for moving data to a remote cluster and running one job across sites. The tests need different workloads and different definitions of success.

## A faster path changes where work can run

[Internet2, LEARN and TACC](https://internet2.edu/internet2-learn-connect-texas-advanced-computing-center-and-horizon-supercomputer-to-the-nation-at-400-gbps/) announced a 400 Gb/s path to Horizon on December 10. The Austin backbone site gives TACC a new route to the national research network. That figure describes the network connection. End-to-end tests still need to account for the source and destination storage, transfer hosts and concurrent demand.

For a remote job, have the data owner pick a representative dataset, including its real mix of small and large files. Measure time from transfer request until the files are verified and readable by the job. Record WAN throughput, source read rate, destination write rate and metadata time. Measure queue wait separately and include it when comparing the full workflow with a local run. Repeat under daytime load and after interrupting a transfer. Operators should know which stage consumed the time and how much work resumption repeated.

<figure class="lab-figure"><img src="/assets/diagrams/benchmark-the-workflow-across-the-research-wan.svg" alt="Six stages from source storage read to verification, with the link rate covering only the WAN path and the acceptance interval covering all six." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>Request to readable data.</strong> The short bracket is the stage a link rating describes; the accent bracket is the interval the acceptance test times, with a rate or duration recorded for each box inside it.</figcaption></figure>

## Keep cross-site training acceptance separate

A [four-A100 study](https://arxiv.org/abs/2612.17020), covered in [Research Frontiers](/signal/2026-12-07/#research-frontiers-a-physical-wan-study-tests-time-to-training-accuracy), found that LocalSGD with periodic synchronization reached 70% test accuracy 3.87 times faster than standard distributed data parallelism on the authors’ Nancy–Lille path. That result applies to their ResNet-50 runs. The same study found that nominal bandwidth and round-trip time failed to predict the training times in its physical and shaped-network tests.

For a cross-site allocation, first run a short control on the intended route. Capture collective timings, straggler ranks and useful throughput while competing jobs are active. Then compare synchronization policies at a fixed model, optimizer and accuracy target. Report time to target, peak validation quality and accelerator-hours, including retries. A policy that makes epochs shorter can still take longer to reach the result.

Require evidence for the placement decision. A site can be excellent for bulk ingest and local training even when a job split across sites misses its deadline. Measure both paths before using one network rating to justify both.
