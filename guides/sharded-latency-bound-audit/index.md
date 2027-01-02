---
layout: resource
title: "HPC sharded latency bound audit"
seo_title: "HPC Sharded Latency Bound Audit: Quantiles and Offered-Request Deadline SLO"
description: "Audit heterogeneous integer latency histograms, uncertainty at a deadline, missing requests and conservative pooled nearest-rank quantile bounds with a tested offline Python tool."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable benchmarking tool
permalink: /guides/sharded-latency-bound-audit/
---

A benchmark team may retain latency histograms rather than individual requests, especially when a cluster serves multiple workload classes or many GPU inference replicas. One release can change the bucket grid. A record of completed requests can also omit a failed or missing shard. A mean of per-replica p99s, or a pooled interpolation over incompatible bins, is not a defensible procurement result. This tool calculates conservative bounds without guessing locations within buckets, and separately checks deadline success against all declared offered requests.

Download the [Python sharded latency bound audit](/assets/lab-tools/sharded-latency-bound-audit.py), [known-answer manifest](/assets/lab-tools/sharded-latency-bound-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). Python 3 standard library only. The tool does not collect traces, send work, read a telemetry backend or test a cluster. It accepts explicitly reviewed, disjoint integer-nanosecond latency intervals, not Prometheus samples directly.

## Evidence contract before any conversion

The [Prometheus histograms and summaries guide](https://prometheus.io/docs/practices/histograms/) and [Prometheus 3.9 query functions reference](https://prometheus.io/docs/prometheus/3.9/querying/functions/) explain histogram bucket aggregation and the interpolation used by the quantile query. Follow the [inference histogram qualification](/writing/inference-histogram-aggregation-acceptance/) for operating counters, resets, instrumentation coverage and service definitions. The present offline tool differs: it tracks the exact range of possible values in a pooled nearest-rank statistic, even if exported integer bins differ across shards. It does not implement Prometheus's native or classic histogram interpolation.

Predeclare a finite offer cohort and a single latency definition such as client-observed time from request acceptance to complete valid response. Include all agreed queueing and retry effects in the contract. Fix model, precision, workload class, clock boundary and observation window before comparing results. Distinguish a logical work item from a network attempt. An independent sanitized offer roster must assign each request to exactly one accounting shard, including transferred work and retried attempts. A successful outcome must have passed the task's correctness gate. Do not treat timeouts, rejected requests, failed checks or abandoned work as observed successful latency.

From independently reconciled successful completions, build **non-cumulative**, closed integer intervals. A bucket with inclusive upper boundary 100 ns and previous upper boundary 50 ns becomes [51,100] only if the observed measurement was integer nanoseconds and the original boundaries were exact integers. The first nonnegative bin can start at zero. For cumulative counters, subtract adjacent cumulative *count increments* within the same verified histogram snapshot/window. A reset, mismatched scrape windows, missing series, fractional rate estimates, different units or nonintegral floating-second bucket edges prevents direct conversion. Derive defensible integer enclosures externally, or hold instead of silently rounding. An overflow interval with no established finite upper bound has `high_ns: null`; do not cap it at the deadline or last finite bucket.

Each count describes a mutually exclusive successful group. Different shards may use overlapping bin ranges, but within each shard intervals must be sorted, nonoverlapping and closed. Gaps are permitted only when no observations lie there. Empty bins must be omitted. All shard counts must reconcile to the offered cohort. The tool matches shard IDs to a declared roster, not individual request identity; it cannot detect an upstream duplicated offer, reused request, lost event or incorrect conversion if counts balance. Establish identity, completeness and provenance outside this tool. Keep sensitive logs private; the short identifiers are syntax-checked, not anonymized.

## What the two acceptance gates mean

| Manifest field | Purpose |
| --- | --- |
| revision, cohort, unit | Sanitized evidence identity, fixed offer cohort, literal ns |
| expected_shards, shards | Exact unique shard roster and per-shard rows |
| offered, failed, missing | Counts of offered, known unsuccessful and unresolved outcomes |
| bins | Successful observed counts, inclusive low_ns and high_ns or null |
| deadline_ns, required_success | Inclusive deadline and positive exact fraction of all offered work |
| quantile, quantile_limit_ns | Positive exact fraction (nearest-rank of observed successes only) and inclusive upper limit |

A row must satisfy offered = sum(success bins) + failed + missing. Bounds are integer, up to 2^63−1 ns/count; roster at most 512 shards and 4,096 bins total, manifest at most 1 MiB. Fractions are rational with denominator at most one million. Booleans, duplicate field keys/IDs, invalid shapes, overlap and impossible totals are rejected.

For the deadline success lower bound, count every successful observation whose bin upper endpoint is no greater than the declared deadline. For the upper bound, also count observed successful bins whose lower endpoint permits attaining the deadline, and allow all unresolved offers to have completed successfully within it. Known failures never contribute. These are conditional bounds assuming the counts represent a complete, nonduplicated offer cohort. An unresolved result is not automatically a success: it expands only the upper end. A passing lower bound means enough observed evidence meets the threshold even in the least favorable compatible completion. A failing upper bound means even the most favorable completion cannot satisfy it. Anything else is indeterminate. A zero-offer cohort does not pass.

For the pooled successful-latency quantile, set rank = ceil(q × N), N being the count of observed successful items. Compute a weighted order statistic of all bin lower endpoints (weights = counts), then one of the upper endpoints, with an unbounded endpoint sorted after finite values. Sorting is by interval endpoints, not by shard order. Order statistics are coordinatewise monotone: each actual item lies between its two endpoints, so the actual rank statistic lies between these extrema, independent of intra-bin distribution. This argument is conditional on the declared independent per-item interval constraints and may be conservative if external evidence restricts feasible joint values. The quantile passes only if a finite upper endpoint is within the limit and fails only if the lower endpoint exceeds it. If there are no observed successes, there is no quantile, not a zero result. The two gates answer different questions; a service with few fast successes can pass the successful-only quantile and fail the offered-cohort deadline.

The decision is eligible for review only if both gates pass. Exit 0 = both pass, 1 = hold on fail or indeterminate, 2 = invalid manifest. These are count bounds, not confidence intervals or an assurance about future traffic. If completeness is itself a purchase gate, require zero unresolved outcomes in addition to the tool's conservative decision. A stricter contract may also use the lower bound on successful deadline attainment as the sole service criterion.

## Local control: incompatible bin grids and missing work

```text
Shard A (6 offers): 3 × [0,100]; 2 × [101,300]; 1 failed
Shard B (4 offers): 2 × [40,190]; 1 × [201,+∞); 1 missing
                             deadline 200 ns
5 definite on-time, at most 8 on-time out of 10
8 observed successes; rank ceil(0.9 × 8) = 8, [201,+∞)
```

The values are intentionally small synthetic integer coordinates, not observed device or service latency. The arrays and counters are invented test inputs. Run offline:

```console
$ python3 sharded-latency-bound-audit.py sharded-latency-bound-fixture.json
```

Selected fields from the January 2, 2027 local execution:

| Quantity | Actual fixture output |
| --- | --- |
| Offered / observed successful / failed / missing | 10 / 8 / 1 / 1 |
| Definite / possible within 200 ns | 5 / 8 |
| Required deadline success | 4/5; indeterminate |
| Observed successful p90 rank and interval | rank 8; lower 201 ns, upper null |
| Quantile limit | 300 ns; indeterminate |
| Result | hold; exit 1 |

The known answer and CLI, boundary, malformed-input tests passed. 600 seeded small finite interval cases were checked against exhaustive enumeration of every compatible per-item integer value combination; both interval extrema and threshold count extrema agreed. No GPU, server or physical fabric was exercised.

## Qualification procedure and decision

Start with a bounded isolated acceptance run and a fixed sanitized roster. Inspect exporter contract and raw counter epochs before deriving per-shard noncumulative counts. Correlate all offers and final outcomes independently. Keep every failure, timeout and unresolved record and retain the original histogram and conversion assumptions. Use complete traces or add an exact deadline boundary in a controlled staging release if the old bucket geometry obscures the decision. Never drop slow or unresolved work merely to obtain a tighter bound.

Compare the same offer workload and quality thresholds across versions with identical window semantics and full accounting. If the two gates pass, proceed to matched load, demand distribution, throughput, energy and total accepted-work cost review; do not treat a finite successful p99 bound as a complete latency guarantee. If the result is indeterminate, record which interval or missing group permits both outcomes and collect finer independently bounded evidence. Do not rebin by uniform-density assumptions to change a hold into a pass. If a gate fails, retain the failure and restore the previous qualified staging exporter/serving profile as appropriate. No live settings are changed by this utility.

Use the related [cross-clock timing uncertainty audit](/guides/clock-interval-audit/) to qualify event-time intervals first, the [GPU benchmarking guide](/guides/gpu-benchmarking/) for workload and accepted-result evidence, and the [engineering field library](/guides/engineering-field-library/) for more offline commissioning tools.
