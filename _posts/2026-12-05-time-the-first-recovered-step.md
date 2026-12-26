---
layout: post
title: "Time the first recovered step on preemptible GPU clusters"
seo_title: "GPU Training Recovery: Benchmark the First Resumed Step"
description: "Wirewalk Analysis explains how to benchmark Spot GPU recovery, compare shared Lustre with local staging, and price lost training work."
summary: "Measure from interruption to the first useful training step. The storage restore is only one part of the recovery bill."
date: "2026-12-05T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/time-the-first-recovered-step/
tags: [GPU, Storage, Kubernetes]
---

**Opinion.** Before committing to preemptible GPUs for distributed training, require a recovery test that starts when the job loses capacity and ends when it completes its first useful step after recovery. A fast checkpoint restore can leave the job waiting for a full set of workers, or force it to repeat a large portion of training. Both costs belong in the decision.

## What the customer report tells us

In a [December 4 Google Cloud post](https://cloud.google.com/blog/products/containers-kubernetes/ai-training-and-kv-cache-inference-on-gke-with-managed-lustre), Atlassian reports approximately five-minute restores following preemption after moving distributed PyTorch training from an NVMe-based setup to shared Managed Lustre on GKE. The [Signal coverage](/signal/2026-11-30/#hpc-ai-news-google-details-shared-lustre-for-gke-training-and-recovery) summarizes the deployment. The account gives a concrete reason to test shared storage. It does not provide a distribution for replacement capacity, the recovery stages, or simultaneous restarts by several jobs.

## Put two clocks on the run

Record the interruption time, the time all required workers are scheduled and ready, volume readiness, checkpoint load completion, process-group initialization, and completion of the first synchronized training step from the recovered state. Record the last durable checkpoint’s step and the step reached before interruption. Together they show elapsed downtime and the amount of work that must be replayed. A successful read is only part of an application-level restore. Validate model and optimizer state, step and sampler position, and expected loss behavior.

<figure class="lab-figure"><img src="/assets/diagrams/time-the-first-recovered-step.svg" alt="Two timelines for one recovery: training steps between the last durable checkpoint and the interruption that must be replayed, and wall time from interruption to the first useful step." width="960" height="420" loading="lazy" decoding="async"><figcaption><strong>Two clocks on one recovery.</strong> Read the top line as work lost and the bottom line as time lost; segment lengths are illustrative, not measured.</figcaption></figure>

Run the same job with shared storage and with durable remote checkpoints plus local dataset staging. Hold GPU type, training configuration, checkpoint cadence, and the requested worker count steady. Where the environment permits, run one test with replacement capacity ready and one under realistic queue pressure. In a staging environment, also test a multi-worker interruption and a restart while another job checkpoints. Capture p50 and p95 only with enough repetitions to make them meaningful, and publish the slowest run and the number of samples.

## Price finished work

Include reallocated accelerator time, repeated training steps, checkpoint write overhead, and storage costs in the cost per completed run or target number of training tokens. Track elapsed deadline compliance separately. A job that spends twenty minutes waiting for a replacement may incur little accelerator spend during that wait and still miss an important deadline.

Use the results to decide where to pay for resilience. If scheduling dominates, test a reserved capacity floor or smaller restart groups where the framework supports them. If checkpoint reads dominate, size shared storage for concurrent recovery and verify the effect on neighboring jobs. If replay dominates, evaluate a shorter checkpoint interval against the cost of extra writes. The first recovered step lets operators see which change actually shortens the outage.
