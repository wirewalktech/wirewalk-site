---
layout: resource
title: "HPC paired performance margin gate"
seo_title: "HPC Benchmark Regression and Noninferiority Margin Gate"
description: "Audit matched HPC benchmark runs against a predeclared slowdown margin using an exact binomial directional gate, preserving failed runs and ties."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable procurement acceptance tool
permalink: /guides/paired-performance-margin-gate/
---

A median runtime improvement across matched cluster jobs does not by itself establish that a candidate configuration satisfies a procurement tolerance. A small set of fast runs, some invalid results and a wide dispersion can make a candidate look attractive even when there is little defensible evidence of an acceptable runtime margin.

This offline calculator extends the [blocked A/B benchmark procedure](/writing/test-hpc-benchmarks-with-blocked-pairs/) with a deliberately conservative, exact directional decision at a **predeclared maximum slowdown**. It does not replace the experimental design, numerical correctness oracle, cost model, reliability campaign or performance requirements for the worst rack or service class.

Download the [Python gate](/assets/lab-tools/paired-performance-margin-gate.py), [synthetic ten-block CSV](/assets/lab-tools/paired-performance-margin-fixture.csv) and [MIT license](/assets/lab-tools/LICENSE.txt). Requires Python 3 standard library; no network, cluster commands or physical benchmark are performed.

## Establish the comparison contract before collecting data

Choose one fixed workload, accepted result criterion, hardware allocation, time boundary and one change under qualification (for example, a compiler build, a GPU driver branch or a solver configuration). Compare both baseline A and candidate B within each independently sampled, representative block. Where feasible randomize AB or BA order in advance, retain the order manifest, and design away carryover. A block may consist of two complete jobs on the same reserved nodes in a comparable interval. Individual MPI ranks, iterations and multiple measurements within one job are not independent blocks.

Predeclare the roster, number of blocks, maximum candidate elapsed-time slowdown percentage and the overall directional error budget. For example, a five percent limit means the candidate time must be strictly below 1.05 times baseline time to contribute evidence favorable to the margin. This margin is an operational decision, not a statistical quantity. Define exact treatment of censors, incomplete campaigns and failed runs before starting. This implementation holds the gate if any listed result fails verification, or if the planned number of blocks has not been recorded; it does not remove failed runs or infer a runtime from missing data.

The [NIST sign-test reference](https://itl.nist.gov/div898/software/dataplot/refman1/auxillar/signtest.htm) and NIST's [Comparing Instruments, Technical Note 2106, section 4.2.2](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2106.pdf) explain the paired-direction/binomial approach. Sources reviewed January 1, 2027. Wirewalk's adaptation below uses the **ratio limit** rather than a zero absolute difference, retains ties in the denominator, and splits the declared error budget between two possible directional decisions. It is not an implementation of a vendor benchmark or a copy of NIST software.

## Input schema

The CSV header must match the fixture exactly.

| Field | Required interpretation |
|---|---|
| block_id | Unique predeclared block identity (reconcile against separate roster) |
| order | AB or BA; actual order within that block |
| baseline_seconds, candidate_seconds | Finite positive elapsed seconds for correct results; missing allowed only when a run is flagged invalid |
| baseline_valid, candidate_valid | Literal true or false following the agreed scientific/semantic validity check |

Use decimals of at most 12 integer and 8 fractional digits. Preserve raw original timing records and precision separately. Supply one row for each predeclared block including failed ones; do not replace an unfavorable row with a retry unless the campaign plan explicitly defines that treatment, and retain all attempts in the evidence register. The gate checks unique IDs and count, not a separate manifest or treatment assignment, so reconcile both before making a decision.

## Decision rule

For each correct block, compare B with A times the predeclared ratio threshold. Count strict below-threshold signs, strict above-threshold signs and exact ties. Suppose the independent representative blocks share the target distribution. When the probability of a strict favorable sign is at most one half, the exact upper tail of a binomial variable with probability one half bounds the chance of seeing at least the observed favorable sign count. Similarly test the reverse direction at the same boundary. Fractions are used for threshold comparison and binomial summation, avoiding floating point misclassification at the boundary.

For a planned family error budget alpha, reserve alpha/2 per direction. A tail at or below the directional allocation produces PASS_MARGIN (below limit) or REGRESSION (above limit). Otherwise return HOLD. Retain ties in the total block count for both tails, but credit neither direction with a favorable sign. This is conservative relative to dropping ties. Neither a HOLD nor a lack of significant evidence of regression proves equivalence. This test concerns the probability of signs across blocks (or a median under suitable distribution conditions), not arithmetic mean runtime, tail latency or the probability that a particular production job meets the margin.

Use an independently justified, comparable block sampling design. A high count of signs from repeated trials on one rack under one persistent contention event does not guarantee the binomial model. Do not repeat the test after every new observation, tune the threshold after looking at signs, or select the best of many candidates without a prespecified multiple-testing plan. A pass for a representative mixed workload is not a pass for each stratum; use separate appropriately powered gates where a fabric, solver, rack or service class has its own requirement.

## Run the known-answer fixture

The bundled CSV contains **synthetic timing values**, not a measured cluster result. Nine of ten supplied pairs are below the 5% limit; one exceeds it. The following command ran locally January 1, 2027:

```console
$ python3 paired-performance-margin-gate.py paired-performance-margin-fixture.csv \
    --planned-blocks 10 --max-slowdown-pct 5 --alpha-pct 5
```

Selected fields from the actual JSON output:

| Field | Value |
|---|---:|
| Recorded / planned blocks | 10 / 10 |
| Candidate/baseline threshold | 21/20 |
| Below / above / at margin | 9 / 1 / 0 |
| Family alpha | 1/20 |
| Directional alpha | 1/40 |
| Below-limit exact upper tail | 11/1024 |
| Above-limit exact upper tail | 1023/1024 |
| Decision | PASS_MARGIN |

The favorable tail is approximately 0.010742188, below 0.025. It is not the probability that the configuration is safe or the probability of a real-world slowdown. The one out-of-limit block is visible and requires a separate worst-block or diagnosis policy if such a deviation is unacceptable. At a five percent family budget, even five unanimously favorable independent blocks produce a one-sided tail of 1/32 and therefore HOLD; six produce 1/64 and can pass. That arithmetic illustrates a minimum decision possibility, not a sample-size recommendation. Design the sample size for the anticipated variation and operational coverage beforehand.

Exit status 0 means the specified model passed the margin gate; 1 means HOLD or REGRESSION (distinguish JSON decision); 2 means invalid input or read failure. The tool does not authorize rollouts, alter scheduler configurations or infer causal performance differences.

## Release evidence and rollback

- Keep an [evidence manifest](/guides/benchmark-evidence-integrity/) with run IDs, version and hardware inventory, placement, thermals, performance counters, workload checksum, complete stdout/stderr, actual times, estimated measurement uncertainty and independent scientific correctness checks.
- Examine every failed or above-limit block and record environmental confounders. Separate predeclared strata; compare raw per-block ratios with the [strong-scaling allocation gate](/guides/strong-scaling-gate/) for scaling decisions. Use [accepted-result tariff accounting](/guides/accepted-result-tariff-audit/) for economics, not the sign result alone.
- Maintain the prior validated software image or configuration until all procurement and operational requirements pass. Roll back if correctness, stability, the agreed margin or a separate tail/SLO gate fails. Requalify on a fresh predeclared campaign after remediation, preserving evidence from the first attempt.
- Independent local validation includes exact enumeration of all binary sign sequences for sizes 1–10 (65 upper-tail cases, 2,046 sequences across sizes), strict tie handling, decimal boundary accuracy, failed/incomplete campaign protection, duplicate IDs, invalid inputs and CLI behavior. Thirteen unit tests ran and passed; no GPU, scientific application or production-cluster benchmark was performed.

Return to the [engineering field library](/guides/engineering-field-library/#acceptance), or discover related material in the [benchmarking reference collection](/library/themes/benchmarking/).
