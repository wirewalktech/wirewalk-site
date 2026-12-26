---
layout: post
title: "Qualify a quantized model before promoting the serving release"
seo_title: "Quantized LLM Release Validation: FP8, INT4 and Paired Quality Gates"
description: "Compare model quantization candidates through paired per-task quality, output failures, kernel compatibility and service-class acceptance."
summary: "Smaller model files and faster throughput count only after the candidate preserves the required model behavior."
date: "2026-12-26T11:59:00-05:00"
category: "Benchmarking"
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/quantized-model-release-acceptance/
tags: [Inference, LLM, Quantization, GPU, vLLM, Model Evaluation]
content_type: Architecture decision guide
domain: AI serving and accelerators
---

A reduction in model-weight precision can change the feasible hardware footprint or speed of model serving. It can also change the behavior of the model in ways that are not visible in a throughput chart. A provider with a compressed checkpoint and a framework that loads it has supplied a candidate; it has not established either application quality or capacity at the service boundary.

Quantization is not one hardware capability. Weight-only compression, weight-and-activation arithmetic, KV-cache format, scale granularity and the kernel/backend used to run them are different parts of the stack. Compare the [vLLM 0.10.2 quantization support documentation](https://docs.vllm.ai/en/v0.10.2/features/quantization/) and its specific method links. Hardware compatibility tables describe supported implementations at that version, not proof that arbitrary model architectures and checkpoint formats use an optimized kernel. Requalify any different release, accelerator and model combination.

## 1. Define the candidate release unit

Pin the original model revision and tokenizer/chat template. Save the quantization recipe, calibration corpus manifest, weight/activation and KV-cache formats, calibration/scale method, checkpoint contents, engine build, accelerator driver/runtime and startup log identifying the actual implementation. If the deployed framework can fall back to a different execution path, confirm which path ran. If an optimized path is unknown, mark it unknown and do not assume hardware-native arithmetic from the checkpoint label.

Use a restricted evaluation corpus kept separate from quantization calibration. Separate the quality gate from deployment load testing, but keep the same candidate artifact through both. Define scoring rubrics before opening the candidate results. Depending on the workload, include structured-output parse/match, domain-specific correctness, long-context retrieval, instruction following, numerical tasks, refusal policy or safety outcomes. Randomly sample representative tasks and preserve explicit rare/high-consequence categories with minimum counts.

## 2. Pair the result records

Evaluate the baseline and candidate on the same approved items with equivalent prompts, output constraints and sampling policy. Use deterministic settings where appropriate, but don't assume reproducibility across kernel implementations, hardware or precision. For stochastic workflows use matched repeated trials and aggregate at the logical item level to avoid counting correlated completions as independent observations.

The schema below is a useful starting record after applying the independently specified evaluation rubric. Assign pass/fail per item for each model and preserve reason codes for failure; timeouts and invalid outputs count against accepted work. Pair item IDs before analysis. Include both paired disagreement directions rather than comparing only two averages.

| Pair outcome | Interpretation |
| --- | --- |
| Baseline pass, candidate pass | No observed regression on this rubric and item. |
| Baseline pass, candidate fail | Regression attributable to the changed release only under controlled conditions. |
| Baseline fail, candidate pass | Improvement with the same qualification caveat. |
| Both fail | Existing unresolved behavior; not evidence of acceptable quality. |

If model output contains sensitive information, keep detailed records restricted. Public benchmark reports can use aggregated counts, version identifiers and rubric descriptions without publishing input/output text.

## 3. Use paired acceptance, not a single aggregate

Set maximum tolerated regression and minimum acceptable success rate by workload class, with stricter catastrophic failure criteria where genuinely required. Compare absolute percentage-point differences and discordance counts by class. Report the sample size and uncertainty: a small cohort with no failures cannot establish a low rare-event rate. If many observations are related to the same document, user or prompt template, account for that clustering in uncertainty calculations. A confidence interval requires defensible sampling and a method appropriate to the paired design; do not imply that the raw difference alone bounds risk.

A deliberately small arithmetic worksheet demonstrates the risk of relying on an overall pass rate. This is modeled evidence, not a model run.

| Cohort | Items | Both pass | Baseline only | Candidate only | Both fail |
| --- | ---: | ---: | ---: | ---: | ---: |
| Routine | 80 | 65 | 3 | 9 | 3 |
| High consequence | 20 | 15 | 4 | 0 | 1 |

The baseline accepts 87 of 100 and candidate accepts 89 of 100. But the high-consequence cohort drops from 19/20 to 15/20: 95% to 75%, a 20-point loss. Whether the candidate is acceptable cannot be determined from these invented counts; the point is that a favorable overall number conceals the failed class.

## 4. Promote only the same qualified artifact

After the quality gate, measure fixed offered service demand, accepted completions, latency, memory peaks and resource identity under a bounded staging test. Count quality failures in goodput rather than reporting the fast invalid answers as successful service. Use the existing [offered-trace goodput method](/writing/audit-inference-goodput-by-service-class/). Compare measured cost per accepted response, not model file size alone. Warm cache, batch mix and output-length distributions can differ by implementation and should be controlled or reported.

Promote the exact candidate artifact and verified configuration only after both gates pass. Keep the prior model artifact, serving configuration and routing policy as a tested rollback unit. If switching requires cache invalidation or replicas restarting, include that lifecycle in staging. Do not silently combine a model revision, calibration change and engine upgrade into one candidate then claim precision alone produced the result. This is documentation-reviewed acceptance design with modeled arithmetic, not a hands-on comparison or a performance claim for any GPU listed in the support table.

[More in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).
