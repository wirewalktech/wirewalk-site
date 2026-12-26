---
layout: post
title: "Audit training acceptance across matched runs"
seo_title: "GPU Training Acceptance Test: Compare Matched Seeds and Accuracy"
description: "A practical GPU training regression screen with a runnable Python CSV auditor, paired accuracy deltas, quality floors and traceable acceptance criteria."
summary: "Use a read-only matched-seed audit to distinguish a training-quality regression from ordinary run-to-run variation."
date: "2026-12-22T08:06:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/audit-training-acceptance-across-matched-runs/
tags: [HPC, GPU, AI Training, Benchmarking, Operations]
---

A single training run is a poor regression test when accuracy varies with initialization, execution order or numerical implementation. Before promoting a new accelerator, software stack or preprocessing pipeline, define an acceptance test with an absolute quality floor and matched independent training runs. This guide complements [Wirewalk Analysis on numerical correctness](/writing/reproducibility-is-not-gpu-correctness/) and the [exascale reproducibility study in Signal](/signal/2026-12-21/#research-frontiers-exascale-training-shows-run-to-run-accuracy-variation).

## 1. Establish a comparison contract

Use a nonproduction test allocation. Agree on the target model, dataset revision, data ordering, evaluation split, preprocessing, optimizer and schedule, training budget, evaluation cadence and scoring implementation. Record the accelerator model, driver, firmware, framework, compiler, distributed runtime, rank layout and precision policy. Keep the baseline and candidate configuration identifiable; change only the intended variable.

For a PyTorch 2.16 stack, consult the [versioned reproducibility notes](https://docs.pytorch.org/docs/2.16/notes/randomness.html). Seed all relevant generators, including independent data-loader workers, and use deterministic operations where appropriate. Deterministic algorithms can change performance or reject unsupported operations; apply the same intended policy to both sides and preserve the actual settings. PyTorch does not promise reproducibility across every platform and release even with the same seed.

Choose seeds before running. Each seed is a separate, independently launched training job on each configuration, not another GPU rank or checkpoint of one job. Retain actual source run IDs, evaluation manifests and logs separately. Failed or aborted jobs must be accounted for as failures or rerun under a predeclared rule; do not drop poor results from a comparison.

**How far a seed alone can move the number.** David Picard's 2021 paper [Torch.manual_seed(3407) is all you need](https://arxiv.org/abs/2109.08203) measured it directly. Training the same ResNet9 on CIFAR-10 under 10,000 different seeds gave a mean accuracy of 90.02% with a standard deviation of 0.23 points, yet the best and worst seeds were 1.82 points apart. On ImageNet, with pretrained models and 50 seeds each, the gap between best and worst was about 0.5 points. The seed was the variable in those runs. One candidate run set against one baseline run can land anywhere in a range like that, which is why the gates below are defined over matched pairs.

## 2. Choose the gates before collecting results

A gate is an explicit agreement, not a statistical significance test.

| Gate | Meaning |
| --- | --- |
| Absolute quality floor | Every baseline and candidate run meets the minimum quality criterion. |
| Paired mean | Average candidate minus baseline across matched seeds stays within the allowed absolute decrease. |
| Worst pair | No matched candidate run loses more than the allowed absolute decrease. |
| Completeness | Every seed has exactly one valid baseline and candidate measurement. |

The shipped auditor supports accuracy represented as a fraction from 0 to 1. Thresholds also use fractions: 0.005 means half a percentage point, not a 0.5% relative change. Specify criteria appropriate to the workload. For a large-scale campaign, use pilot variance and a meaningful effect size to design the number of independent runs; at least three pairs are required for this lightweight screen, but three are not a guarantee of statistical power. If formal noninferiority is required, agree on a suitable statistical analysis and sampling plan independently.

## 3. Run the offline audit

Download the [Python auditor](/assets/lab-tools/training-acceptance-audit.py) and [matched-run fixture](/assets/lab-tools/training-acceptance-fixture.csv) into an unprivileged working directory. The following terminal commands were executed with Python 3 in the local editorial workspace on December 22, 2026. The included scores are deliberately constructed fixture data, not measurements from GPUs or a training deployment.

```console
$ python3 training-acceptance-audit.py training-acceptance-fixture.csv --floor .715 --max-mean-drop .005 --max-pair-drop .006
matched_pairs=3
baseline: mean=72.233% min=71.900% max=72.500% sample_sd=0.306pp
candidate: mean=72.100% min=72.000% max=72.200% sample_sd=0.100pp
paired_delta: mean=-0.133pp worst=-0.300pp
baseline_floor: PASS
candidate_floor: PASS
mean_delta: PASS
worst_pair: PASS
SCREEN PASS
$ python3 training-acceptance-audit.py training-acceptance-fixture.csv --floor .715 --max-mean-drop .005 --max-pair-drop .002
matched_pairs=3
baseline: mean=72.233% min=71.900% max=72.500% sample_sd=0.306pp
candidate: mean=72.100% min=72.000% max=72.200% sample_sd=0.100pp
paired_delta: mean=-0.133pp worst=-0.300pp
baseline_floor: PASS
candidate_floor: PASS
mean_delta: PASS
worst_pair: FAIL
SCREEN FAIL
$ echo $?
1
```

The CSV header is `seed,configuration,accuracy`; configuration must be `baseline` or `candidate`. The script rejects duplicate measurements, incomplete pairs, invalid or nonfinite scores, invalid thresholds and fewer than the required number of pairs. It reads files locally, does not modify them, and requires no GPU or network. Exit 0 means the selected screen passed, exit 1 means a quality gate failed, and exit 2 means the input or configuration was invalid.

Replace the fixture with the independent job-level evaluation scores. Archive the CSV, raw evaluation output, selected criteria, exact command line, software manifest and resulting report alongside performance telemetry. Use a separate collection of deterministic known-answer tests to check arithmetic integrity; the auditor cannot detect omitted runs, subtle corruption, fabricated scores or data leakage.

## 4. Review and promote

Keep the prior accepted environment available. Compare throughput, wall time, peak memory and energy per completed workload alongside quality. A candidate that speeds up training but fails the absolute floor should not be promoted merely because it is faster. Likewise, matching accuracy cannot establish that the underlying arithmetic or hardware is sound.

For a failure, check dataset fingerprint, evaluation code, seed handling, preprocessing, precision, framework and driver changes before changing the acceptance limits. Investigate hardware integrity with a separate approved procedure, especially if discrepancies follow a device or node. If the gate fails, hold rollout, restore the accepted configuration if necessary, and collect evidence before retesting. This tool was exercised with the included fixture, not on a production cluster.

Continue with the [cluster acceptance guide](/guides/cluster-acceptance/) and [GPU utilization and MFU analysis](/writing/reading-gpu-utilization-mfu-honestly/) to build a quality-aware performance acceptance plan.
