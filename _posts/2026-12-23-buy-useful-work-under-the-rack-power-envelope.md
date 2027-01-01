---
layout: post
title: "Buy useful work under the rack power envelope"
seo_title: "GPU Cluster Procurement: Benchmark Within the IT Power Envelope"
description: "Wirewalk Analysis argues for measuring accepted workload goodput under a fixed rack or cluster IT power budget, rather than buying accelerator count or peak throughput."
summary: "A power-constrained GPU deployment should be accepted on useful throughput, quality and tail latency within its measured IT envelope."
date: "2026-12-23T08:09:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/buy-useful-work-under-the-rack-power-envelope/
tags: [GPU, HPC, Procurement, Benchmarking, Power]
---

**Opinion.** If electrical delivery is the limiting resource, an accelerator procurement should be evaluated on accepted workload throughput within that resource constraint. Accelerator count and peak arithmetic throughput remain useful inventory facts; neither is a sufficient acceptance metric. The configuration with the most accelerators is not necessarily the winner, and the one with the fastest individual accelerator may not be either.

## Evidence for a different comparison

In its December configuration disclosure, [Giga Computing reports](https://www.gigabyte.com/us/press/news/2481) that National Tsing Hua University's SC26 student competition system used 14 GH200 nodes capable of drawing 22.4 kW at full speed but operated under a 10 kW competition cap. The underlying event was in November; this is new reporting, not a new December experiment. The [official competition awards](https://sc26.supercomputing.org/program/awards/) identify CSCS/ETH as overall winner. The vendor's reported workload results do not establish a universal scaling or power-efficiency advantage. The [Signal report](/signal/2026-12-21/#hpc-ai-news-nthu-discloses-gh200-power-capped-competition-configuration) separates the configuration disclosure from the competitive outcome.

An [AMD preprint](https://arxiv.org/abs/2612.35957) newly listed in [Research Frontiers](/signal/2026-12-21/#research-frontiers-amd-power-aware-planning-compares-more-capped-gpus-against-fewer-at-full-power) reports that more MI355X training GPUs at reduced GPU power can outperform fewer GPUs at full power under the tested plans, with reported speedups of 1.21–1.46×. Its measured MI325X serving plans also demonstrate why latency constraints matter. The larger 64-GPU scenarios are projections, not a measured rack acceptance campaign. Neither the paper nor the competition disclosure substitutes for measuring a buyer's workload.

Two further preprints complicate the picture. [WattVisor](https://arxiv.org/abs/2612.35900) reports that co-resident MIG tenants can interfere at a shared power limit; the proposed policy's results are simulations. A [study of waiting and admission](https://arxiv.org/abs/2612.36686) reports lower inference energy at some loads but not all, with tail-latency trade-offs. Our [WattVisor assessment](/signal/2026-12-21/#research-frontiers-wattvisor-models-power-interference-between-gpu-partitions) and [admission assessment](/signal/2026-12-21/#research-frontiers-waiting-briefly-can-change-inference-energy-economics) preserve their evidence limits. These studies are not independently reproduced production findings.

## Specify the experiment in the purchase agreement

Power is an instantaneous rate; energy is its time integral. A low average GPU power reading does not demonstrate that rack input stays within an agreed peak envelope. Lower energy per request is also not, by itself, evidence of adequate serving capacity. The procurement comparison needs both.

<figure class="lab-figure"><img src="/assets/diagrams/buy-useful-work-under-the-rack-power-envelope.svg" alt="A schematic power trace whose average sits below the agreed peak envelope while two short excursions cross above it." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>Power versus energy.</strong> The solid horizontal line is the average the energy figure gives you; the highlighted peaks are what only a peak reading at the same boundary shows.</figcaption></figure>

Ask the facilities and platform teams to define the measured IT boundary, approved maximum and required reserve; the supplier should identify the board, module, host and fabric telemetry available inside it. Qualified facilities personnel must determine electrical and cooling design limits separately. The workload test is not an electrical safety certification.

Compare two or more feasible configurations under the same available IT envelope: fewer accelerators at full approved operating settings, more at reduced approved settings, and a topology suited to the application's communication requirements. Match the software, request or job trace, data and quality objective. Include unused accelerator time, host overhead, fabric transfers and checkpoint traffic. Account for failed jobs and rejected requests rather than counting only successful fast ones.

For serving, record accepted requests or useful tokens per second together with tail latency and quality. For training, record completed quality-qualified work per wall-clock hour, not nominal FLOPS or a favorable step rate alone. Measure energy per accepted unit of work at the same boundary. Validate sustained mixed-load behavior, including simultaneous tenants. These metrics can disagree: publish the disagreement rather than choosing whichever number favors a particular system.

## Require evidence beyond the happy path

A power cap may alter clocks, memory behavior and communication overlap; it may also move the bottleneck to CPU memory or the network. Compare job shapes, queue delay and failure recovery. Rerun after a material firmware or scheduling-policy change, and retain the previously accepted configuration until the relevant gates pass.

The companion [power-envelope comparison guide](/writing/compare-gpu-configurations-under-a-power-budget/) provides an offline screen and matched-run data contract. It is a way to evaluate observed results, not to prescribe power settings. The final test should be a repeatable acceptance artifact that a buyer, operator and supplier can all inspect. That is more useful than discovering after commissioning that the advertised accelerator capacity cannot deliver the required work within the site's actual power envelope.

**Related acceptance guide:** [Coincident rack power windows and aligned load excursions](/writing/qualify-gpu-rack-coincident-power-excursions/).
