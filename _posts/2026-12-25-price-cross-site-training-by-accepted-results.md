---
layout: post
title: "Price cross-site training by accepted results"
seo_title: "Distributed AI Training Costs: GPU Hours, WAN Egress and Acceptance"
description: "Wirewalk Analysis compares cross-site GPU training economics using accepted model quality, completion time, accelerator-hours, transfer charges and recovery."
summary: "Before leasing dispersed GPUs, establish whether a complete, accepted training run costs less than the matched single-site alternative."
date: "2026-12-25T08:09:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/price-cross-site-training-by-accepted-results/
tags: [AI Infrastructure, HPC, GPU, Networking, Training, Procurement]
content_type: Opinion
domain: AI infrastructure economics
---

**Opinion.** A cheaper accelerator-hour is not necessarily a cheaper trained model. When a job spans data centers, the buyer also acquires the behavior of the WAN, the transfer tariff, the coordination overhead and the risk of a partial run that cannot be recovered before its deadline. Treat the accepted training result as the procurement unit; compare the whole cost of obtaining it.

## One optimization problem, two different training regimes

In [The Cost of Going Wide](https://arxiv.org/abs/2612.39967), researchers modeled synchronous 3D-parallel training of Megatron-Turing NLG 530B, partitioning pipeline stages across TCP-connected sites. Their modeled training-time multipliers for three sites were 1.01–1.60 across the United States and 1.23–4.77 across three continents, from tuned to untuned transport. In the modeled multi-provider tariff, egress alone added 28% of the single-site budget at three sites and 226% at seventeen sites. These are scenario-specific model and emulation results, **not completed 530B training runs on a commercial global cluster**. Actual bandwidth, pricing, placement and transport tuning could move the frontier. See the [Signal evidence assessment](/signal/2026-12-21/#research-frontiers-the-cost-of-going-wide-llm-training-across-geo-distributed-gpu-networks).

A separate [heterogeneous DiLoCo preprint](https://arxiv.org/abs/2612.39911) studies an alternative synchronization regime. Its authors report cross-vendor training on MI250 and V100 clusters that tracked a homogeneous run and experiments on unequal clusters with 40M- and 150M-parameter models. They also report that an asynchronous variant plateaued above the synchronous variant and a proximal-term experiment did not sufficiently reduce local divergence. That work is experimental evidence about a different algorithm and scale, not a way to substitute the synchronous study's cost figures into DiLoCo economics. [Research Frontiers](/signal/2026-12-21/#research-frontiers-scalable-decentralized-training-on-heterogeneous-gpu-clusters) tracks its baselines and limits.

## A procurement worksheet that cannot hide egress

Start with a single-site reference run, then price the same job placed across sites. Fix the acceptance criteria before the quotes arrive: model and data versions, training budget, validation metric and threshold, time to target and deadline, checkpoint durability, recovery requirements, and acceptable numerical variance. If changing the optimizer or synchronization interval, treat that as a distinct candidate with its own quality evaluation, not an identical job.

| Cost component | Evidence to retain |
| --- | --- |
| Accelerator and host capacity | Billed hours by site, device type and reservation terms, not just active kernel time. Include waiting for the slowest stage. |
| Cross-site traffic | Measured bytes by direction and provider boundary; price the billable traffic at the applicable contract tier. Distinguish transfer, transit and reserved-link fees; avoid double counting. |
| Data and state | Dataset staging, checkpoint writes and copies, retained storage and retrieval, and the cost of repeated staging. |
| Recovery and failed attempts | Billed work lost, replayed steps, reserved idle capacity, transfer during recovery, and time to restore a verified checkpoint. |
| Accepted output | Validation curve, reproducibility tolerance, deadline outcome, and number of runs satisfying all criteria. |

For each candidate, sum the **actual** charges for all attempts within the acceptance campaign, including unsuccessful attempts, then divide by the number of accepted results. A campaign with zero accepted results has no finite cost per accepted result. For planning, use a sensitivity range based on supplier quotes and observed rates, not a universal assumed cloud discount. Keep fixed link costs and reserved capacity on the same accounting horizon for both options. Avoid crediting idle resources with speculative savings while denying the reference system the same accounting treatment.

<figure class="lab-figure"><img src="/assets/diagrams/price-cross-site-training-by-accepted-results.svg" alt="Three training attempts feed one total of charges, which is divided by the single attempt that met every acceptance criterion." width="960" height="420" loading="lazy" decoding="async"><figcaption><strong>Every attempt is billed; only accepted ones divide the bill.</strong> An illustrative three-attempt campaign: follow all three attempts into the total, then note that the divisor counts only the highlighted one.</figcaption></figure>

## Put the network and the recovery path in the bid

Require a bounded pilot at the intended sites and software versions. For synchronous training, include per-stage execution and wait, communication completion, egress counters and the slowest-hop sensitivity. For periodic local updates, include progress to the same validation threshold, not just steps per second; record worker imbalance, global synchronization cadence and outer optimizer settings. Repeat enough to describe variability. Run an authorized, isolated interruption and checkpoint recovery test before making a claim about deadline reliability. Measure useful progress rather than counting the time to a successful process restart.

The [research WAN acceptance guide](/writing/benchmark-the-workflow-across-the-research-wan/) distinguishes staged data movement from one job spanning sites; the [matched training acceptance guide](/writing/audit-training-acceptance-across-matched-runs/) supplies the evidence discipline for comparable trials. This is the financial extension: a good cross-site design is one that meets an explicit quality and completion objective for less total cost or provides a justified availability benefit. A low GPU rental rate, alone, establishes neither.
