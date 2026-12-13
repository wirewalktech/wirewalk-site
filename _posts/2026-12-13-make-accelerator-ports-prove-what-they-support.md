---
layout: post
title: "Make accelerator ports prove what they support"
seo_title: "Accelerator Portability: Acceptance Tests for GPU Kernels"
description: "Wirewalk Analysis proposes procurement tests for accelerator ports, covering numerical parity, production shapes, workload speed and repeatable builds."
summary: "Require runnable evidence of correctness, performance and support before accepting a workload on a new accelerator."
date: "2026-12-13T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/make-accelerator-ports-prove-what-they-support/
tags: [HPC, GPU Clusters, Benchmarking]
---

**Opinion.** When a vendor says a model runs on a new accelerator, ask which parts of the workload your team can rebuild, validate and support after the vendor leaves. Put those obligations in the purchase acceptance criteria.

Two recent papers illustrate different pieces of the problem. [Alloy](https://arxiv.org/abs/2612.16421), [covered in Signal](/signal/2026-12-07/#research-frontiers-alloy-tests-executable-documentation-for-emerging-accelerators), found that providing tested primitives improved the share of generated matrix kernels that were both correct and fast on one RISC-V research accelerator. The [nano-vLLM case study](https://arxiv.org/abs/2612.16993), [also covered in Signal](/signal/2026-12-07/#research-frontiers-a-nano-vllm-case-study-checks-moe-inference-contracts), uses machine-checked contracts for parts of a mixture-of-experts implementation. The proof applies to the authors’ model of the components. A deployed runtime still needs tests with the intended driver, compiler and hardware.

## Turn a working port into an acceptance matrix

Start with traffic or job traces from your existing platform. Select common shapes, the largest supported shapes and cases at precision, memory or placement boundaries. For serving, include mixed prompt lengths, uneven expert routing and a phase that crosses nodes. Agree on numeric tolerances and one task-level quality check before running benchmarks. Record the coverage of each optimized path and run an untuned shape to expose any silent fallback. Flag an unsupported shape explicitly so the scheduler or service can route it elsewhere.

Use the fastest supported implementation on the incumbent platform as the comparison. Measure throughput within the same latency deadline at the same model quality, plus total accelerator hours for the run. Capture the host time and collective-call time when a faster kernel shifts the bottleneck. Record the supported configurations individually; a strong result for one batch size should carry only as far as that test coverage.

## Require an operations team to reproduce the result

Have your team build and run the matrix using the vendor’s delivered packages on a clean node. Keep the kernel examples, test inputs, expected outputs, compiler and runtime versions, and a record of which execution paths ran. Repeat a small set on the next supported software image before rollout. Name the party responsible for restoring parity when a driver, compiler or runtime update changes behavior. That agreement turns a successful demo into capacity you can put behind a service commitment.
