---
layout: post
title: "Benchmark the workflow before picking an inference engine"
seo_title: "Inference Benchmarks: Replay the Workflow Before Choosing an Engine"
description: "Wirewalk Analysis explains how to test dependent model calls, deadline success and cost per completed workflow when choosing vLLM, SGLang or another serving configuration."
summary: "Independent request tests can shortlist inference engines. Replay the dependent calls and score completed workflows before committing capacity."
date: "2026-12-04T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/benchmark-the-workflow-before-picking-an-inference-engine/
tags: [AI, GPU, Benchmarking]
---

**Opinion.** If your application sends several dependent requests to an inference engine, make completion of the entire workflow a procurement acceptance test. Use request-level throughput to screen candidates. Reserve the final decision for the configurations that finish the most correct workflows within the deadline at an acceptable cost.

## When a dependency changes the ranking

A familiar load test turns each model call into an independent arrival. In production, the next call may wait for a generated query, a tool response or a step that fails and needs a retry. Flattening the calls changes when work reaches the queue and can hide how slow steps accumulate along the critical path. A configuration that wins on requests per second can leave users with fewer completed workflows.

<figure class="lab-figure"><img src="/assets/diagrams/benchmark-the-workflow-before-picking-an-inference-engine.svg" alt="Two timelines of the same three model calls: flattened, where all three arrive at once, and replayed, where each call waits for the previous one and its tool before the workflow finish is compared with a deadline." width="960" height="420" loading="lazy" decoding="async"><figcaption><strong>Flattened versus replayed.</strong> Schematic, not measured data: the calls are the same in both rows, and only the lower row has a workflow finish time to hold against the deadline.</figcaption></figure>

Prashant Kumar Pathak tested this distinction in a [December preprint](https://arxiv.org/abs/2612.04608), also covered in [Research Frontiers](/signal/2026-11-30/#research-frontiers-when-does-a-cheaper-llm-serving-benchmark-pick-the-wrong-deployment-a-preregistered-test-across-models-and-engines). The study ran eight configurations of vLLM and SGLang with two 7B models on one RTX A6000. The author reports that replay retaining call dependencies had no measured excess selection loss against live calibration at the tested deadlines. Flattening produced some ties that admitted worse Qwen configurations. The preregistered hypothesis of more than five percentage points of average harm failed on both engines, and the Mistral comparisons showed no positive excess. The paper covers one task family and two repetitions, so the magnitude is uncertain for production workloads.

## What to put in the acceptance test

Use three workloads from your own application, such as a short common path, a lengthy dependent chain and a retry-heavy path. Replay arrival bursts between workflows and preserve the order of dependent calls within each workflow. Fix the model revision, quality target, input and output limits, and scoring rules across runs. Start with measured tool-delay distributions if you need to isolate serving from external variability. Run a smaller live check afterward to see whether replay changes the finalist ranking.

Measure completed workflows within deadline per GPU-hour. Record elapsed time and correctness at the workflow boundary, and track queue wait, model time, external service delay and retries separately. Include both cold and warm runs when prefix caches matter. Compare the cost per successful workflow under steady load and during bursts. Decide how to break ties before running the test. Procurement can then distinguish a genuinely lower-cost configuration from a cheaper hourly rate that produces less usable work.

Keep both tests in the operating playbook. The request test helps isolate engine regressions. The workflow test tells you whether changes to batching, admission or hardware allocation actually improve the service people use.
