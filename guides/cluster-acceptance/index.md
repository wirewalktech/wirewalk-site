---
layout: resource
title: We need to accept a new cluster
seo_title: We need to accept a new cluster
description: Plan independent HPC and AI acceptance around useful workloads, correctness, recovery and a reproducible handover.
parent_url: /guides/
parent_title: Problem guides
nav_section: guides
eyebrow: Start with the problem
---

## Start with one question

What research must the delivered system support, with what correctness, turnaround and recovery criteria? Agree this before comparing any headline benchmark.

## A useful route through the evidence

Use the [GPU benchmarking and troubleshooting guide](/guides/gpu-benchmarking/) to organize matched GPU workloads, fabric checks, reliability and the power envelope into one reusable evidence worksheet.

1. **[Choose what each test establishes](/writing/hpl-benchmarking/)** — A compute result is useful evidence for its scope; it cannot stand in for the research workload.
2. **[Measure the communication baseline](/writing/osu-micro-benchmarks/)** — Record placement and binding, then add the concurrency the real workload needs.
3. **[Qualify GPU communication](/writing/nccl-tests-collective-bandwidth/)** — Check intra-node and inter-node behavior without substituting a headline collective result for application work.
4. **[Include shared-storage behavior](/writing/ior-mdtest-parallel-storage/)** — Test bulk and metadata paths with agreed data, layout and concurrency.
5. **[Recover useful work](/writing/distributed-ai-checkpoint-storage-restart-testing/)** — Verify a restart and its recovery objective, not just the existence of a checkpoint file.

## Keep the first experiment small

Use a bounded test allocation or agreed maintenance window. Save the exact workload, node selection, software and configuration before changing one variable. A repeatable result from a small test is more useful than a large run whose conditions cannot be reconstructed.

[Download the benchmark run record](/assets/lab-tools/benchmark-manifest.json) and [acceptance checklist](/assets/lab-tools/acceptance-checklist.csv). The manifest is an illustrative starting template; fill in actual identities and criteria before using it as evidence.

## Validate numerical integrity and training quality

Start with [the separate numerical acceptance gates](/writing/reproducibility-is-not-gpu-correctness/), then use the [matched-run training audit and downloadable scorecard](/writing/audit-training-acceptance-across-matched-runs/) for an offline quality-regression screen. Keep actual job-level evidence, and evaluate arithmetic integrity separately from run-to-run training accuracy. This also complements the [MPI scale-test audit](/writing/bounded-mpi-request-window/).

## Qualify the IT power envelope

[Compare GPU configurations under a power budget](/writing/compare-gpu-configurations-under-a-power-budget/) using a common measured boundary, reserve, workload, quality and latency limits. The downloadable auditor ranks only configurations that pass the selected observed gates; it does not certify electrical safety.

## See how the investigation could look

[Read the related illustrative lab scenario](/investigations/gpu-rail-matching/). It explains the hypotheses, evidence and decision points without claiming a customer result.

[Explore the relevant service](/services/hpc-ai-benchmarking/), [see sample deliverables](/samples/) or [read how procurement works](/procurement/). You can use the guides and tools without starting an engagement.

[Explore more practical checks in the HPC engineering field library](/guides/engineering-field-library/#acceptance).

## Gate each powered phase

[Reconcile utility service and commissioned IT capacity](/writing/buy-ai-cluster-power-by-commissioned-phase/) before releasing the next equipment phase. Keep the measurement boundary and workload acceptance evidence with the phase record.

## Check continuity through frontend maintenance

Use the [frontend maintenance acceptance worksheet](/assets/lab-tools/hpc-frontend-maintenance-acceptance.csv) in staging. Capture separate results for job progress, project access and checkpoint restoration. Record the last validated step, recovery time and evidence before declaring a system ready for maintenance. The [maintenance analysis](/writing/accept-hpc-jobs-through-login-maintenance/) describes the rehearsal.

## Plan release dependencies

The [offline acceptance release planner](/guides/acceptance-release-planner/) keeps staged checkout, evidence review and downstream workload release distinct. Download the Python script and synthetic register to identify failed, unrun or unreviewed prerequisites before handover.

At design review, use the [GPU fabric optical power envelope planning audit](/guides/optical-envelope-audit/) to check both sides of a declared receive-power window before independent physical lane and workload qualification.

For service readiness, use the [spare compatibility and service-case audit](/guides/spare-compatibility-audit/) to screen physical inventory against declared simultaneous repair demands before relying on replacement coverage.
