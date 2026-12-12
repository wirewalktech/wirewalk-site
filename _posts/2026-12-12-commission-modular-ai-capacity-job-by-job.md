---
layout: post
title: "Commission modular AI capacity job by job"
seo_title: "Modular AI Data Centers: Commission Schedulable GPU Capacity"
description: "Wirewalk Analysis proposes phased acceptance tests for modular data centers, including rack power, cooling, fabric reach, and degraded operation."
summary: "Tie expansion milestones to contiguous, schedulable GPU capacity under normal and degraded conditions."
date: "2026-12-12T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/commission-modular-ai-capacity-job-by-job/
tags: [HPC, GPU Clusters, Data Centers, Benchmarking]
---

**Opinion.** Accept a modular AI facility against the jobs it can run at each delivery phase. For each phase, require a rack-level power and cooling envelope, a placement map for large jobs, and an explicit operating limit during maintenance.

[Hitachi’s December 10 release](https://www.hitachi.com/content/dam/hitachi/global/en/press/files/2026/12/261210.pdf), covered in [Wirewalk Signal](/signal/2026-12-07/#hpc-ai-news-hitachi-standardizes-a-6-mw-module-for-rack-scale-ai), describes a 6 MW minimum design unit for racks that include GB300 NVL72 and Vera Rubin NVL72. It combines building systems, power distribution, cooling and monitoring. Hitachi is considering a first project in Kanagawa, with construction completion targeted for fiscal 2027. The release describes a design and a target. Site acceptance still needs to establish what the installed equipment can sustain.

## Translate the design into job placement

For every module delivered, map the racks by usable power, cooling zone, fabric domain and storage path. Record the maximum schedulable contiguous allocation for each job class. A 64-GPU single job and 64 independent inference replicas impose different requirements on placement and fabric bandwidth. Include the capacity available with a planned maintenance outage and note any dependency shared by adjacent modules.

Ask the procurement team to distinguish facility power from usable IT power at the racks and record the operating envelope for the actual rack mix. Require the capacity table and the commissioning evidence as phase deliverables. Have facilities, networking and cluster operations each sign off on the limit that their team can sustain.

## Qualify a live module before adding the next

Run representative collective-heavy training and sustained inference alongside checkpoint or model-load traffic. Have the commissioning team exercise the approved degraded operating scenarios while collecting rack temperatures, GPU power capping, link errors, job step timing and the oldest pending allocation. Verify when scheduler placement has to change as capacity is withdrawn. Measure the time until the largest supported job can be admitted again.

Repeat the test when a second module joins the first. Confirm that adding racks preserves the contracted job shape and the expected fabric and storage service under both normal and degraded conditions. Mark each phase complete when operators can schedule and sustain the agreed workload, including through a maintenance window.
