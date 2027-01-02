---
layout: resource
title: "HPC acceptance: failure probability confidence gate"
seo_title: "HPC Reliability Acceptance: Exact Failure-Rate Confidence Bound and Trial Planner"
description: "Plan fixed reliability acceptance trials and evaluate exact one-sided binomial failure-probability bounds across predeclared HPC workload strata."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable reliability acceptance tool
permalink: /guides/failure-risk-gate/
---

A new cluster may complete a hundred small test jobs without failure and still be unsuitable for a workload that requires a failure probability below one percent per submitted job. A sequence of short, easy jobs is not equivalent to a sequence of full-size jobs. Nor does the absence of a failure establish that its probability is zero. This offline gate converts a **predeclared, bounded, fixed-sample acceptance plan** into a conditional upper confidence bound on failure probability. It allows assessment of more than one required scenario without treating multiple nominal 95% intervals as a single 95% acceptance family.

Download the [Python failure risk gate](/assets/lab-tools/hpc-failure-risk-gate.py), [synthetic JSON fixture](/assets/lab-tools/hpc-failure-risk-fixture.json), and [MIT license](/assets/lab-tools/LICENSE.txt). Python 3 standard library only; it reads one local JSON file, emits JSON, and touches no workload, scheduler, hardware or network. The code is an original planning and review aid, not a certification or a benchmark.

## Define the observation unit

Decide what constitutes one attempt before the first trial. For a checkpoint restore, one attempt might include committed checkpoint identification, restore to the target release and topology, numerical state verification, and resumption within an agreed time. A retry after an unacceptable interruption is not a new independent success that erases the original failure. For inference serving, a unit could be a fixed complete request trace executed under a declared arrival process; treating all requests within one burst as independent may be unsound. For MPI, an entire job with a deterministic output check and a fixed time limit is often more interpretable than counting every rank or message as a separate trial.

Fix success/failure criteria, trial count, topology and versions, data classes, sampling strategy, cooldown and recovery conditions before recording observations. Count missing or unresolved outcomes according to the prespecified adverse-outcome policy rather than quietly removing them. Retain every attempt identity, start/end and result, test definition, fault evidence and environment signature in the private register. The tool receives aggregate counts, not those registers, and cannot prove completeness.

Each stratum needs plausible independent Bernoulli trials with a constant failure probability for the intended population. Shared firmware defects, repeated execution on one node, temperature, bursty load, overlapping faults, retry chains or the same seed may induce dependence. Non-stationary behavior across configuration or workload revisions invalidates the common-probability model. Deliberately injected faults test recovery conditional on a fault; their frequency does not estimate naturally occurring job failures. Do not use this model when these concerns cannot be resolved. Choose a suitable clustered design, survival/reliability model or a separate deterministic fault gate instead. The input flags record the reviewer's judgment, not proof; when false the tool refuses to supply an inferential bound. Do not mark them true merely to satisfy a purchase criterion.

## Statistical contract

For one stratum with n attempted trials and k adverse outcomes, the unknown failure probability is p. The [NIST exact binomial confidence limit method](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm) gives a one-sided upper limit by inverting the binomial lower-tail probability. The [SciPy 1.17 binomtest documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.stats.binomtest.html) documents the exact binomial test and confidence-interval method; an alternative of less gives a one-sided upper bound on an event probability. Here the event is explicitly a failure. This is a frequentist confidence procedure, not a posterior probability that the system meets its target.

For a single desired family confidence C and m predeclared scenarios, use per-stratum alpha = (1-C)/m. This Bonferroni allocation bounds the chance of any confidence interval failing to cover its true parameter by the sum of their noncoverage allowances. It does not require independence *between* strata; within-stratum binomial assumptions remain essential. The upper limit u solves P(X ≤ k | p=u)=alpha for k<n, and is 1 for k=n. For zero failures, u=1-alpha^(1/n). The number of entirely failure-free trials needed for a bound no greater than target t is approximately ceil(log(alpha)/log(1-t)); the tool applies a small conservative numerical margin. When k>0, invert the cumulative probability with monotone bisection. The code compares the log lower-tail at the target to log(alpha) with a small conservative guard, and reports the upper bound for review. Do not use rounded displayed bounds to retest a borderline decision.

At 95% family confidence a single independent scenario with a 1% target needs 299 failure-free trials under this model; three scenarios with the same target require 408 per scenario. These are mathematical design counts, not measured reliability. They are not a general sample-power plan when some failures are expected: for that, separately define an acceptable and unacceptable failure probability and assess the fixed-sample design's power. A real acceptance gate may require deterministic correctness, completion-time percentiles, independent fault recovery and capacity evidence in addition.

## Run an isolated fixture

The fields are:

| Field | Meaning |
| --- | --- |
| family_confidence | 0.80–0.999 |
| plan_frozen_before_trials | True only if the scenario set, trial counts and decisions were fixed before observations |
| strata[].id | Unique short non-sensitive identifier |
| strata[].trials | 1–10,000 observations |
| strata[].failures | Integer between zero and trials |
| strata[].target_failure_probability | 0.000001–0.99, proportion, not percent |
| strata[].iid_justified | Whether the reviewer has justified the binomial model |

The maximum is 16 strata and 65,536 input bytes. Invalid values, duplicate keys, duplicate IDs and extra fields are rejected. A stratum's planning count beyond the tool's trial limit indicates the need for a separately reviewed design, not permission to split one scenario arbitrarily. The output status is eligible-for-review only if all strata meet the conditional bound and both assumption flags. Exit 0 means eligible-for-review, 1 means hold, and 2 means invalid input.

The following transcript was captured from an actual isolated local run on January 2, 2027; the counts are synthetic and not observations of hardware:

```console
$ python3 hpc-failure-risk-gate.py hpc-failure-risk-fixture.json
{
  "family_confidence": 0.95,
  "per_stratum_alpha": 0.01666666666666668,
  "status": "hold",
  "strata": [
    {
      "id": "cold-start",
      "trials": 400,
      "failures": 0,
      "target_failure_probability": 0.01,
      "conditional_upper_failure_probability": 0.010183653259820286,
      "planned_zero_failure_trials": 408,
      "within_tool_trial_limit": true,
      "status": "hold-insufficient-evidence"
    },
    {
      "id": "restart",
      "trials": 100,
      "failures": 0,
      "target_failure_probability": 0.01,
      "conditional_upper_failure_probability": 0.04011658597799617,
      "planned_zero_failure_trials": 408,
      "within_tool_trial_limit": true,
      "status": "hold-insufficient-evidence"
    },
    {
      "id": "mixed-load",
      "trials": 400,
      "failures": 0,
      "target_failure_probability": 0.01,
      "conditional_upper_failure_probability": null,
      "planned_zero_failure_trials": 408,
      "within_tool_trial_limit": true,
      "status": "hold-assumptions"
    }
  ]
}
```

The fixture holds, with exit 1. The first stratum's upper bound is approximately 1.018%, above its 1% threshold; the second is about 4.012%. For mixed load no bound is issued because independence and a common probability are not justified. Even 400 consecutive synthetic successes per stratum do not establish the target in a three-stratum family. The independent local tests use direct combinatorial sums for 300 small cases and compare 120 conditional upper bounds against the installed SciPy 1.17.0 exact method (maximum observed absolute difference below 5e-13). These validate the implementation on those cases, not the suitability of the input evidence.

## Deploy the evidence gate, not the model as policy

Use the existing [acceptance scope coverage gate](/guides/acceptance-scope-coverage/) to reconcile every required scenario and test revision; the [benchmark evidence integrity tool](/guides/benchmark-evidence-integrity/) checks supporting manifests. For real deployments, initially produce reports offline alongside current acceptance procedures. Before applying any report, confirm with the workload owner that the sampled population matches the intended production scenario. Compare failure definitions and observation units across cohorts; do not pool hardware versions or change strata after seeing results. Treat tests interrupted by infrastructure as adverse or unresolved according to the frozen protocol. Disclose operational incident logs separately; their exposure/population may differ from the controlled acceptance trials.

Never sample until the first favorable interval and call it a fixed-sample 95% result. Repeated threshold checks and ad hoc extensions require a prespecified sequential procedure or a new independent validation campaign. If a report holds, retain the old supported configuration, investigate the failures or assumptions, obtain a reviewed revised plan and run the required additional independent campaign. A successful result is still conditional evidence for the declared scenarios, not a guarantee of future reliability or mean time between failures. The procurement decision must also include workload correctness, fault coverage, support obligations and recovery/operational readiness. The tool changes nothing on the cluster, and discarding the report is the rollback.

See the [engineering field library](/guides/engineering-field-library/) and [checkpoint dependency audit](/guides/checkpoint-retention-dependency-audit/) for complementary recovery requirements.
