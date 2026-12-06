---
layout: post
title: "Buy GPU capacity your jobs can actually use"
seo_title: "GPU Procurement: Qualify Capacity Before Comparing Hourly Rates"
description: "Wirewalk Analysis explains how to compare reserved GPU offers using launchable job shapes, fabric and storage acceptance tests, and cost per completed run."
summary: "A standardized GPU-hour gives buyers a price to compare. Validate the job size and the infrastructure attached to it before committing capacity."
date: "2026-12-06T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/buy-gpu-capacity-your-jobs-can-use/
tags: [GPU, HPC, Procurement]
---

**Opinion.** Ask every GPU supplier to quote a launchable job shape alongside its hourly rate. A price for 64 GPUs tells a distributed-training team little until it knows whether one job can use all 64 at once, where they sit on the network, and how it gets its data in and out.

## What the auction priced

[Compute Exchange reported](https://compute.exchange/blogs/compute-exchange-completes-inaugural-gpu-capacity-auction-at-nvidia-gtc-dc) that its December auction cleared at $5.00 per GPU-hour for Blackwell and $6.50 for Blackwell Ultra under 12-month contracts starting April 1, 2027. Its [December 5 follow-up](https://compute.exchange/blogs/standardized-auctions-proof-of-concept-for-tradable-compute) identifies bare-metal eight-GPU B200 and B300 SXM nodes and predefined service and settlement terms. [Wirewalk Signal](/signal/2026-11-30/#hpc-ai-news-compute-exchange-reports-its-first-standardized-gpu-capacity-auction) tracks the result. The reported prices apply to those contracts. They provide no measured time to train for a particular cluster or job.

## Define the largest allocation you need

Write down the smallest and largest accelerator groups the team will use, the placement and locality required, and the startup and replacement windows the workload can tolerate. Ask which properties are guaranteed at your target scale. An inference fleet of independent replicas can often use isolated nodes. A synchronized training job needs its full allocation and can lose time every step to one slow path.

Require one acceptance run at the quoted scale using your image, a representative data sample, and the intended storage mount. Run the collective patterns the model uses, including all-to-all where expert parallelism requires it. Then run a short training or serving job alongside representative tenant traffic where the offer permits it. Record where the ranks landed, step-time tails, data staging time, and whether the same job launches after a replacement node arrives. Keep acceptance and availability criteria in the written offer.

## Compare cost at the workload boundary

Use cost per completed training run or per successful inference request within its deadline. Include billed idle capacity, storage, data transfer, and the work repeated after failures. Track the time to obtain a full allocation separately. If the job cannot run at the promised shape, a favorable GPU-hour price has limited value to that workload.

Keep a price benchmark and a technically qualified supplier list. A clearing price belongs in the first. The second is what lets a team move a workload between providers with a known performance and recovery envelope.
