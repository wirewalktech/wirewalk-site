---
layout: post
title: "Put cold starts in the inference capacity plan"
seo_title: "GPU Inference Capacity Planning for Cold Starts"
description: "Wirewalk Analysis proposes cold-start acceptance tests for GPU inference, covering weight loading, runtime warmup, placement and rollout capacity."
summary: "Measure how long a replica takes to serve traffic before counting it toward failover or rollout capacity."
date: "2026-12-15T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/put-cold-starts-in-the-inference-capacity-plan/
tags: [HPC, GPU Clusters, Benchmarking]
---

**Opinion.** Treat a replica as capacity only when it can answer representative traffic within the service deadline. The difference between when a process starts and when a useful replica arrives matters during both a rollout and an unplanned loss of capacity.

[NVIDIA’s TensorRT-LLM release candidate notes](https://github.com/NVIDIA/TensorRT-LLM/releases/tag/v1.4.0rc7), [covered in Wirewalk Signal](/signal/2026-12-14/#hpc-ai-news-tensorrt-llm-release-candidate-details-startup-constraints), give specific examples. NVIDIA reports that one Mistral Large 4 NVFP4 configuration can take about an hour to load weights from NFS. It also flags slower startup with the default cache manager on GB200 and a startup hang for some multi-host configurations without cross-host NVLink. These observations are specific to that candidate and those configurations. They identify phases to measure on any serving stack.

## Time each phase all the way to useful traffic

Record when a replica is requested, when it receives an allocation, when weight loading completes, when collectives initialize and when warmup ends. Close the measurement only after it serves a representative request within both the first-token and per-token latency targets. Keep the image, weights, parallel layout, filesystem and cache settings in the test record.

<figure class="lab-figure"><img src="/assets/diagrams/put-cold-starts-in-the-inference-capacity-plan.svg" alt="A timeline of five cold-start phases from replica requested to a representative request answered inside the latency targets, with capacity counted only at the end." width="960" height="360" loading="lazy" decoding="async"><figcaption><strong>Cold-start phases.</strong> Read left to right; the replica counts as capacity at the last mark, and the bracket is the interval the remaining replicas have to cover.</figcaption></figure>

Repeat with a warm node, an empty node-local cache and a replacement in a different fault domain. Run several replacements together while existing replicas serve load. A shared filesystem or registry that handles one cold start can contend with itself when an entire rack restarts. Record aggregate read throughput and the slowest replica. Bound initialization time and surface the failing stage in readiness telemetry.

## Reserve enough ready capacity to cover the gap

Before deployment, test whether the remaining replicas can carry expected traffic for the entire replacement interval. Limit concurrent drains to what that test supports. If model staging dominates, compare local staging with direct load from shared storage and include checksum validation, disk consumption and cache eviction. If placement dominates, have admission detect allocations that lack the required fabric before the serving process launches.

Put these checks in procurement and release acceptance. Require the supplier or platform team to show what happens during an empty-cache rollout and a failure-domain loss. The result tells operators how many ready replicas to reserve and how quickly they can safely replace the rest.
