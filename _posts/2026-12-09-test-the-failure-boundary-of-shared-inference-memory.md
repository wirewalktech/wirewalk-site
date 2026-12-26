---
layout: post
title: "Test the failure boundary of shared inference memory"
seo_title: "Shared CXL Inference Memory: A Failure and Recovery Acceptance Test"
description: "Wirewalk Analysis lays out a CXL inference-cache acceptance test for worker loss, memory pressure, fallback, and tail latency against GPU-direct RDMA."
summary: "Treat cache ownership and recovery as procurement requirements for rack-scale inference memory."
date: "2026-12-09T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/test-the-failure-boundary-of-shared-inference-memory/
tags: [HPC, CXL, Inference, Benchmarking]
---

**Opinion.** A shared key-value cache earns a spot in the inference rack when workers can lose access to it and still deliver a predictable service. Include cache pressure, a worker restart and a shared-pool outage in the purchase acceptance test.

## A fast handoff changes who owns recovery

[TraCT](/signal/2026-12-07/#research-frontiers-tract-shares-inference-kv-blocks-across-hosts-over-cxl) publishes the prefill worker’s KV blocks to shared CXL memory for both immediate handoff and future prefix reuse. The [authors’ preprint](https://arxiv.org/abs/2612.13607) reports one-third of LMCache’s p99 time to first token at 100 ShareGPT sessions on an A6000 prefill/decode pair. The paper uses matched cache capacity and a host-staged NIXL configuration. Its full-rack discussion draws on coordination microbenchmarks. I would use that evidence to justify a pilot and require a direct RDMA benchmark before committing to a production topology.

The shared-memory expander in the study lacks cross-host cache coherence and atomics. The software has to manage visibility and keep a reader from using a block after it has been reclaimed. Review that lifecycle with the operators who will own it. Ask what makes a block valid, what happens to an in-flight write when its producer disappears and how a restarted worker detects obsolete state. Check that a replaced worker has a clear path to rejoin.

## Benchmark the changeover under load

Run shared CXL memory and an available GPU-direct RDMA design at the same usable cache capacity with the same model, worker placement, request mix and latency targets. Include cold and warm prefixes, short prompts mixed with large cache misses and tenants with uneven reuse. Record p99 time to first token, inter-token latency and requests that meet both targets. Track duplicate prefill work and bytes moved to GPU memory. Include the GPUs or CPU cores required to carry fallback traffic in the cost.

On the test rack, restart a prefill worker during publication, restart a reader during a transfer and fill the shared pool while both classes of worker are busy. Then disconnect the pool in the test environment. Verify that incomplete cache blocks cannot be reused, measure time to the first request within the latency target and keep measuring until the request backlog clears. Force cold misses through the fallback at peak load and confirm operators can identify the cause from telemetry.

<figure class="lab-figure"><img src="/assets/diagrams/test-the-failure-boundary-of-shared-inference-memory.svg" alt="A prefill worker publishes KV blocks to a shared CXL pool that a decode worker reads, with four numbered fault injection points and a dashed fallback path around the pool." width="960" height="440" loading="lazy" decoding="async"><figcaption><strong>Where to break it.</strong> Each numbered circle is one fault from the paragraph above; the dashed path is the fallback whose capacity the purchase has to include.</figcaption></figure>

## Put degraded capacity in the purchase decision

Write down the minimum goodput and maximum time to recover that the service can tolerate with the pool unavailable. Require an observable fallback plus spare capacity sized for the resulting prefill load. A platform that meets those terms and improves steady-state goodput has an architectural case. If the fallback requires most of the original cluster, include those resources when calculating the savings.
