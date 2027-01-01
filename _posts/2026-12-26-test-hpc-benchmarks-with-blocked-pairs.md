---
layout: post
title: "Use blocked A/B pairs to avoid misleading HPC benchmark gains"
seo_title: "HPC Benchmark Repeatability: Randomized Blocked A/B Runs"
description: "Plan matched benchmark pairs across nodes and time windows, preserve failed attempts, and summarize speedups without hiding variability."
summary: "Reduce confounding from rack choice, cache state and time of day when comparing two HPC software configurations."
date: "2026-12-26T12:05:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/test-hpc-benchmarks-with-blocked-pairs/
tags: [HPC, Benchmarking, GPU, Performance, Reproducibility]
content_type: Benchmark methodology
domain: Performance engineering
---

The cleanest baseline in a benchmark presentation often comes from running configuration A on Tuesday and the candidate B on Thursday. The apparent difference also contains changes in node placement, storage contention, cache state, cooling and production background load. A sequence of faster candidate runs is not strong evidence if the configurations were tested in systematically different conditions.

The [NIST discussion of randomized block designs](https://itl.nist.gov/div898/handbook/pri/section3/pri332.htm) describes blocking on known nuisance factors and randomizing the remaining treatment order. Adapt this principle to HPC experiments: each block contains matched A and B runs, and the treatment order is assigned before the work starts. This is distinct from matching only software parameters across tests; it is an experimental design for making environmental variation visible.

## Choose the block and the response variable

Start with one representative application and one changed factor, such as a compiler revision, numerical library or runtime parameter. Freeze the data source, input sizes, expected numerical criteria, rank/thread layout, GPU and CPU allocation, software revisions and timeout. Define one primary measure, for example elapsed seconds to correctly complete a fixed simulation. An invalid result must not count as an unusually fast result.

A block is a unit within which both configurations can be tested under sufficiently similar conditions. It might use the same reserved node set in a contiguous window. Plan blocks across representative racks, days and load conditions. Separate cold-cache and warm-cache experiments, or specify an approved cache reset protocol; never clear a shared production cache. For thermal or startup carryover, define a reset or settling criterion in advance. If two runs cannot be made comparable within a block, that block design is inadequate.

Randomly choose AB or BA order per block using a recorded seed and preserve all attempted runs. The randomized order is meant to reduce bias, not eliminate carryover. Run a separate long-duration or realistic concurrency test; small A/B jobs cannot model every aspect of fleet behavior.

## Compare the paired ratios rather than pooling all A and B times

For equal correct work and elapsed seconds, use A_seconds / B_seconds as gain (greater than one favors B). Comparing within each block does not turn multiple ranks or repeated samples from the same job into independent experiments. Keep the distribution across block results visible: count, range and median are useful descriptive statistics. Small repeated-run samples are not evidence for a tight confidence interval or a universal performance uplift.

The [offline comparison script](/assets/lab-tools/fleet-acceptance-planning.py) consumes a deliberately synthetic [six-block CSV](/assets/lab-tools/paired-hpc-times-fixture.csv). Both configurations and each pair's order and correctness status are recorded. The script rejects duplicate blocks, invalid times, failed or incomplete blocks and unknown order. It does not silently discard a failed candidate.

```console
$ python3 fleet-acceptance-planning.py pairs paired-hpc-times-fixture.csv
blocks=6 A/B speedup min=0.970 median=1.044 max=1.078
```

The actual command ran against the fixture, not an accelerator workload. In those supplied numbers the median ratio suggests a modest gain, but some blocks regress. An acceptance agreement that requires every representative block to achieve at least parity would reject the candidate. An agreement with a distribution-based gate might reach another conclusion. Decide before measurement; tolerance or minimum improvement should reflect experiment and business requirements, not the nicest result.

## Make the failure and retry policy explicit

For every run, keep timestamps, node IDs, version hashes, telemetry, raw log path, result validation, and disposition. If a workload failed because of a scheduler outage, leave the record and use the predeclared retry rule. If it failed due to the candidate, that is part of the candidate's outcome; do not remove the block to improve the average. Record both unsuccessful and repeated observations. Distinguish a change to measurement procedure from a remediation.

Avoid comparing only GPU kernel timers if the target is end-to-end job time. Include staging and durable result completion where required, while maintaining separate stage timings for diagnosis. If inference is the workload, [offered-demand and service-class acceptance](/writing/audit-inference-goodput-by-service-class/) is a better boundary than per-kernel speed.

## Report reproducibility as well as the score

Publish the workload definition, hardware and placement, software and environment, block/order manifest, individual result records and acceptance rule. SPEC's [SPEChpc 2021 run and reporting rules](https://www.spec.org/hpg/hpc2021/docs/runrules.html) illustrate how suite-specific disclosure and validation establish the comparability of a published score. This article is not a SPEC run procedure and the fixture data are not SPEC results. If you use that suite, follow its own license and run rules.

Before promoting B, repeat a larger representative campaign or independent reproduction and observe operational behavior under shared load. Roll back to A if the correctness, reliability or agreed performance gate fails. A modest measured improvement that survives multiple environments and a fixed decision rule is more valuable than a much larger number obtained from incompatible runs.

For a separate predeclared directional margin decision on complete, independently sampled blocks, use the [paired performance margin gate](/guides/paired-performance-margin-gate/).

[More in the HPC engineering field library](/guides/engineering-field-library/#acceptance).
