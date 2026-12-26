---
layout: post
title: "Price the handoff before buying a split inference cluster"
seo_title: "Disaggregated Inference Procurement: Price the KV Cache Handoff"
description: "Wirewalk Analysis on how to benchmark disaggregated inference, size the KV-cache fabric, and write acceptance tests for latency, recovery, and cost."
summary: "Separate prefill and decode pools can improve utilization. A procurement test should count the time, network capacity and recovery work needed to move state between them."
date: "2026-12-02T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/price-the-prefill-decode-handoff/
tags: [HPC, NVIDIA GPUs, Networking]
---

**Opinion.** Buy disaggregated inference only after you have priced the handoff. A fast decode engine can make the benchmark look good while requests wait for their cache, a second pool idles during quiet hours, or a lost transfer forces expensive prefill to run again. Those costs show up in a service budget even when neither accelerator is the bottleneck.

## What the announcements establish

[Amazon’s Trainium3SR announcement](https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip) describes a limited-preview system that pairs Trainium3 for prefill with an SRAM-based chip for decoding. Its token-rate result uses Amazon’s Ergo model. [Cerebras and NVIDIA](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference) announced a reference design that moves key-value cache state over RoCE between GPU and wafer-scale systems. These are two different ways to divide the same work, with different operating and support boundaries. The public announcements supply no common workload on which to rank them.

The [November 30 Signal edition](/signal/2026-11-30/#hpc-ai-news) covers the announcements. Its [research section](/signal/2026-11-30/#research-frontiers) also covers a study of pooling sparse-attention indexes on Ascend. [That study](https://arxiv.org/abs/2611.41127) concerns index traffic rather than a complete prefill–decode handoff, but it illustrates a related design trade: a shared service can free memory at the execution replicas while adding a fast device-to-device path to the critical path.

## Put the handoff on the acceptance sheet

Start with the same model, numerical precision, quality checks and request trace for each candidate. Include a colocated baseline with the same service objectives and an agreed cost boundary. For a mixed accelerator design, itemize both pools, the fabric, host memory and any remote cache. Report useful output tokens per dollar while meeting time-to-first-token and inter-token latency targets. Count timeouts, retries and interrupted streams in the outcome.

Measure transfer demand from the trace. Capture cache bytes per request, cache hit rate, time waiting to transfer and effective receiver bandwidth. Run the ordinary traffic mix first, then a burst of long prompts. Averages can conceal a burst that fills receiver queues and delays short requests behind large transfers. Keep cold-cache and warmed-cache results distinct so buyers can tell what a newly restarted pool will deliver.

<figure class="lab-figure"><img src="/assets/diagrams/price-the-prefill-decode-handoff.svg" alt="Flow diagram of split inference: a request trace feeds a prefill pool, KV cache state crosses the fabric to a decode pool, and a colocated baseline sits below for comparison." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>Where the handoff sits.</strong> The orange path is the part a token-rate benchmark of either pool leaves out; the dashed box is the baseline the split design has to beat.</figcaption></figure>

Make recovery part of the timed test. Drain a decode worker under load and separately interrupt a transfer in a controlled staging environment. Record which requests are resumed, which repeat prefill, how much accelerator work is lost and how long it takes to return to the latency target. Assign responsibility for diagnosing a handoff that crosses two vendors’ equipment. The team operating the service needs a trace that follows one request across both pools.

My procurement rule is to reserve the specialized capacity only if it beats the colocated baseline at the service target with realistic bursts and recovery costs included. A system that wins only at sustained peak load can still be the right choice for a well-understood batch tier. A shared interactive fleet has to earn the extra complexity on its own traffic.
