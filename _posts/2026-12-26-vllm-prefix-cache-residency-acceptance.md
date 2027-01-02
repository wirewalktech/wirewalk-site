---
layout: post
title: "Measure prefix-cache residency under inference churn"
seo_title: "vLLM Prefix Cache Benchmark: Token Hit Rate, Eviction and Churn"
description: "Validate local prefix-cache reuse, eviction pressure and prefill latency using controlled traces, token-count deltas and explicit cold and warm scenarios."
summary: "A warm-prefix demonstration is not evidence that cache reuse survives realistic model-serving traffic."
date: "2026-12-26T12:00:00-05:00"
category: "Benchmarking"
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/vllm-prefix-cache-residency-acceptance/
tags: [AI Infrastructure, GPU, Inference, vLLM, KV Cache, Benchmarking]
content_type: Benchmark methodology
domain: AI serving and accelerators
---

Two inference systems with the same GPU and model can deliver different prefill capacity because their workloads reuse different portions of previously processed prompts. An isolated repeated-prompt demonstration tends to maximize that opportunity. A real serving pool has concurrent requests, changing documents and model revisions, and finite cache residency. A high aggregate cache ratio can also be dominated by a few very long repeated contexts while interactive workloads seldom benefit.

This acceptance method targets automatic local prefix caching in vLLM V1, using [vLLM 0.10.2's cache design](https://docs.vllm.ai/en/v0.10.2/design/prefix_caching.html) and [metrics implementation](https://docs.vllm.ai/en/v0.10.2/api/vllm/v1/metrics/loggers.html) as a pinned reference. The implementation maps reusable full blocks from prompt-token-derived hashes and can evict cached blocks to obtain space. Cache keys and metrics evolve between versions; confirm all behavior and names in the deployed revision. It does not validate remote or offloaded KV transfer, covered separately in [shared inference memory recovery](/writing/test-the-failure-boundary-of-shared-inference-memory/).

## 1. Build replay traces with controlled reuse

Prepare synthetic prompts classified by exact tokenizer output—not shared words or character similarity. Freeze model weights, tokenizer and chat template, adapter/quantization, output-token constraints, allocated devices, engine revision, cache budget, admission policy and request routing. Use an isolated staging endpoint and approved bounded request rate and horizon. Never copy customer conversation prefixes into test logs.

Construct several traces with matched intended arrivals and prompt/output lengths:

- Cold and no-reuse control: independent prefixes in a fresh engine.
- Warm reusable control: repeated long shared prefix with distinct suffixes inside one engine; include the first request as warmup and label it.
- Churn trace: interleave the recurring prefix with unrelated prompts while increasing the distinct-prefix working set within the bounded allocation.
- Return trace: reissue the reusable cohort after the churn interval and record whether its prefill benefit survives.
- Distributed-routing test: repeat with your real replica routing strategy if the service uses multiple independent local caches.

You cannot assume that text matching across model revisions or adapters is compatible reuse. Keep version identity explicit and do not reuse cached state across unsupported security boundaries. Test any revision change with a newly initialized approved engine namespace.

## 2. Measure cache residency and latency separately

For the pinned reference version, `vllm:prefix_cache_hits` and `vllm:prefix_cache_queries` count tokens, while `vllm:kv_cache_usage_perc` is a gauge. `vllm:num_preemptions` is a counter. Capture raw per-engine samples and timestamps through your existing approved metrics reader. Preserve consistent labels and process generations. Use differences in the counters over a named interval, not their accumulated lifetime ratio. When the denominator is zero there is no observed hit rate; if counters reset, reject comparison across that reset or segment the run by process generation. Never combine fraction-of-capacity gauge values as if they were cumulative counts.

A high utilization gauge does not by itself establish eviction or preemption. Pair it with cache and preemption deltas under the fixed offered trace and with client-observed first-token and end-to-end latency. Track per-cohort acceptance, unsuccessful requests and actual output, following [the service-class goodput procedure](/writing/audit-inference-goodput-by-service-class/). Compare accepted requests under the same trace and profile rather than attributing all tail changes to cache behavior.

## 3. Calculate interval token reuse offline

Download the [offline token-counter worksheet](/assets/lab-tools/prefix-cache-token-ratio.py), a dependency-free Python 3 script that accepts one or more counter streams. This command was executed locally using deliberately synthetic cumulative counter readings over a common modeled interval, with unchanged engine generations. It is not a server exporter or a GPU result.

```console
$ python3 prefix-cache-token-ratio.py --stream 2000 4000 2800 5000 --stream 1000 3000 1200 5000
stream 1: 800/1000 = 80.0%
stream 2: 200/2000 = 10.0%
combined 1000/3000 = 33.3%
```

The ending lifetime aggregate ratio is 40%, and an unweighted mean of the individual interval ratios is 45%. Neither is the aggregate interval ratio of 33.3%. The offline boundary checks also exercised zero-query intervals, invalid hit counts and detectable counter resets. Restart identity and complete window coverage still have to be checked by the collector: monotonic counters can conceal a restart if enough new events accrue before the next sample.

In a real collection, sum valid token deltas for all compatible streams first, then divide by total queried tokens. Keep per-engine and per-cohort breakdowns to diagnose replica imbalance; a combined 33.3% can hide very different opportunities. If the denominator is zero, emit unavailable rather than dividing by zero. Treat missing/restarted streams as a scope change instead of silently counting them as zero hits.

## 4. Choose a cache policy by useful work

Require cold, warm and post-churn accepted throughput and first-token latency by cohort; cache ratio is supporting evidence, not the service objective. Declare which cache-warming cost is included and keep unsuccessful requests in the denominator. Compare a candidate routing/cache policy against the previous settings on the same workload. If it improves a synthetic warm case but fails the churn or latency contract, retain the previously qualified settings. Use the measurements to decide between more local cache capacity, different routing or a different replica layout—not a universal preferred occupancy percentage. No accelerator or inference server was run for this article; only the offline worksheet and its six boundary cases were executed.

[More in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).

Related engineering method: [Qualify vLLM LoRA adapter identity and mixed-adapter batches](/writing/vllm-lora-adapter-version-batch-qualification/).
