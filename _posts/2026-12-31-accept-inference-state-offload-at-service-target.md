---
layout: post
title: "Accept inference state offload at the service target"
seo_title: "CPU–GPU Inference State Offload Acceptance and Goodput"
description: "Wirewalk Analysis proposes a matched goodput and correctness test for moving mutable inference state from GPU memory to host memory."
summary: "Price the accepted request after including host memory, CPU work and state visibility. Test placement choices at the same quality and latency target."
date: "2026-12-31T08:03:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/accept-inference-state-offload-at-service-target/
tags: [HPC, GPUs, AI Inference, Benchmarking, Procurement]
content_type: Opinion
domain: Inference infrastructure acceptance
---

**Opinion.** A GPU memory shortage is a service constraint. The procurement question is whether a different placement of model state increases the number of validated requests that meet the same latency target. Add host memory and CPU resources to the bill of materials, and count the work required to migrate and recover state when comparing against a larger-memory GPU.

## Where the evidence is strongest

The [GhostCake preprint](https://arxiv.org/abs/2612.47987) studies sparse recurrent model state that is modified in place. Its prototype uses pinned CPU threads to update host rows and a single decode step for requests with different state placements. The mechanism is specific to sparse updates. An append-only transformer KV cache has a different access and consistency pattern.

In the paper's RTX 4090 SDM-7B experiment, Table 4 reports 1.176 requests per second at a 25 ms average later-token target for GhostCake, versus 0.753 for copying rows. The table labels its 0.156 requests-per-second GPU-only queue reference at 50 ms. The host paired a 24 GB RTX 4090 with an EPYC 7C13 and 251.5 GiB of RAM, with up to 32 pinned CPU threads. The goodput point is interpolated at 90% target attainment, with first token within one second and shed requests counted as misses. The SDM weights were random, the arrival workload was synthetic, and the serving comparison disabled migration. It is evidence about the authors' serving mechanism and memory pressure in that setup. It does not establish trained-model quality, live migration performance at that load, or a fleet result. The [Research Frontiers entry](/signal/2026-12-28/#research-frontiers-ghostcake-moves-sparse-recurrent-inference-state-updates-to-host-cpus) records the baseline and hardware.

## Specify the comparison before buying capacity

Use a fixed deployed model, precision, quality threshold, input/output mix and arrival trace. Record three placement choices if the stack supports them. Run the incumbent GPU-only arrangement, a comparable row-copy or supported host-storage path, and the proposed CPU-update policy. Match GPU counts for the diagnostic comparison, then run a separate system-level comparison against the larger-memory candidate. Write down CPU socket placement, host memory footprint, core reservations, interconnect traffic and the actual server cost for each option.

Separate cold initialization, steady mixed load and reconnect or migration cases. The correctness gate should verify which state version resumes, reject stale updates and check deterministic output where required by the service. For nondeterministic policies, run the agreed output-quality check with the same sampling and state policy.

Require a service record with offered, rejected and completed requests. Report goodput at the contractual conjunction of first-token, token-gap and completion thresholds, along with memory headroom and CPU load. Include rejected and timed-out requests in the offered population. An options table should show accepted requests per server-hour, reserved host resources and the evidence from each restart case. Unmatched state policies or latency definitions make the comparison unusable.

Use the [state-offload acceptance worksheet](/assets/lab-tools/inference-state-offload-acceptance.csv) to prepare a staging run. It contains requirements and blank result fields. The [inference goodput guide](/writing/audit-inference-goodput-by-service-class/) describes how to calculate service-class attainment, and the [GPU benchmarking guide](/guides/gpu-benchmarking/) links other commissioning exercises.
