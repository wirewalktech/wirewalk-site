---
layout: post
title: "Reproducibility is not the same as GPU correctness"
seo_title: "GPU Acceptance Testing: Numerical Correctness vs. Reproducibility"
description: "Wirewalk Analysis proposes separate numerical integrity, training-quality and accelerator-portability gates for GPU cluster acceptance."
summary: "A repeatable result can be wrong, while a correct training run need not be bitwise identical. Test these separately before accepting a GPU cluster."
date: "2026-12-22T08:05:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/reproducibility-is-not-gpu-correctness/
tags: [HPC, GPU, AI Training, Benchmarking, Operations]
---

**Opinion.** Accepting a GPU cluster on the basis of a single successful benchmark is a weak assurance of numerical integrity. But imposing bitwise identity on all production workloads is not a good substitute. Architects should write three separate acceptance gates: operation correctness, repeatability of workload quality, and portability across changes in arithmetic or platform. Passing any one of these gates should not waive the other two.

<figure class="lab-figure"><img src="/assets/diagrams/reproducibility-is-not-gpu-correctness.svg" alt="A two-by-two grid of bitwise repeatable or varying results against correct or wrong answers, with the repeatable and wrong cell highlighted." width="960" height="440" loading="lazy" decoding="async"><figcaption><strong>Repeatable versus correct.</strong> Pick the row and column that describe a result; the highlighted cell is the one repeat execution cannot catch.</figcaption></figure>

## Three different risks

Three preprints newly listed in [Wirewalk Signal](/signal/2026-12-21/#research-frontiers-exascale-training-shows-run-to-run-accuracy-variation) illustrate the distinction.

In a [numerical reproducibility study](https://arxiv.org/abs/2612.31708), Intel researchers report final ImageNet-1k top-1 accuracy between 70.62% and 73.07% for ResNet-50, across 340 observations from seven cluster-wide training runs, each using 2,052 accelerator tiles. They also report variation on a separate A100 platform at a single rank, with the framework determinism controls available at the time. The seven cluster runs are the important grouping; 340 observations do not establish 340 independent cluster experiments. A change that moved augmentation to the GPU caused a larger decrease in accuracy than the observed repeat variation.

The [QXScreen preprint](https://arxiv.org/abs/2612.32694) approaches the integrity risk differently. The authors qualified alternative computation paths on A100, H100 and L40S devices, then tested injected instruction faults. Their approach caught approximately three quarters of corrupted outputs under that injection procedure, compared with almost none for repeat execution alone. That is evidence about controlled fault coverage, not an observed probability of detecting naturally occurring defects across a fleet. Its [Signal entry](/signal/2026-12-21/#research-frontiers-qualified-gpu-oracles-test-for-silent-corruption) records the qualification limits.

A [device-arithmetic study](https://arxiv.org/abs/2612.33741) probes TPU and Trainium matrix arithmetic, showing how nominally similar BF16 interfaces can differ in accumulation behavior. Its end-to-end inference comparison relies on emulation; see the [evidence assessment](/signal/2026-12-21/#research-frontiers-tpu-and-trainium-arithmetic-differs-beneath-precision-labels). None of these three studies is an independently reproduced production result.

## Gate 1: Verify operations

Start with deterministic, analytically checkable kernels and known-answer computations. For exact integer operations use exact comparisons where applicable. For floating-point operations, decide the correct comparison and tolerance in advance for each precision and algorithm. Compare against a qualified higher-precision or alternative computation path where one exists. Match the compiler, library version and operation shape.

Repeated output from one device is not independent assurance: the same defect can reproduce the same wrong answer. Record checksums, comparison results, device identity in private logs, and the full stack. Include standard health and error telemetry; use a site-approved investigation and quarantine policy if an unexplained integrity discrepancy persists. Do not interpret injected-fault detection rates as hardware reliability estimates.

## Gate 2: Characterize workload quality

For training, compare repeated independent jobs with paired seeds, fixed model and data revisions, stable preprocessing and equal evaluation conditions. Record run-level metric distributions rather than one favorable score. Establish the absolute quality floor and allowed degradation before seeing candidate results. If testing across racks or configurations, avoid counting rank-level or checkpoint-level observations as independent training runs.

The acceptance artifact should preserve both individual and aggregate scores. When the baseline variance is not known, begin with a pilot and design enough repetitions to resolve a meaningful effect. A few paired runs are a useful operational screen, not a formal proof of equivalence. If outcomes straddle a gate, collect more evidence rather than changing the threshold after seeing the results.

## Gate 3: Qualify changes in arithmetic

A new accelerator generation, compiler, kernel library or precision mode may alter numerical behavior without a hardware defect. Conversely, equal precision names do not establish equal numerical semantics. Compare the same application-level objective and correctness invariants alongside speed, memory and power. Verify the configuration-specific arithmetic path rather than treating a vendor's precision label as a contract for identical bits.

For procurement, put all three gates in the acceptance schedule. For operations, rerun a scoped gate after a firmware, driver, kernel, compiler or preprocessing change; compare against the archived accepted configuration. Reserve the production rollout and the option to roll back until the relevant tests are complete.

The point is not to make every computation deterministic. It is to make discrepancies interpretable. The accompanying [matched training-run audit](/writing/audit-training-acceptance-across-matched-runs/) includes a runnable, offline scorecard for the second gate, and the [PyTorch 2.16 reproducibility notes](https://docs.pytorch.org/docs/2.16/notes/randomness.html) explain why framework and platform changes require particular care.

Related engineering method: [cuRAND offset and stream replay: qualify GPU ensemble sample ownership](/writing/curand-offset-stream-replay-qualification/).
