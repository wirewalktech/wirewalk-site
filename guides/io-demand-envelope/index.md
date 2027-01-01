---
layout: resource
title: "HPC simultaneous I/O demand envelope"
seo_title: "HPC Storage I/O Demand Calculator: Concurrent Checkpoints and Metadata"
description: "Audit synchronized storage demand across a complete job cohort with an offline Python tool, exact rate limits, and a downloadable synthetic fixture."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable storage acceptance tool
permalink: /guides/io-demand-envelope/
---

A storage design can survive each solver's largest isolated checkpoint and still fail when several jobs publish at once. Conversely, adding isolated job peaks that occurred at different times can overstate simultaneous demand. Keep the time alignment, the source roster and the accounting boundary explicit before making either assertion.

Download the [offline Python auditor](/assets/lab-tools/io-demand-envelope.py), [synthetic known-answer JSON fixture](/assets/lab-tools/io-demand-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). Python 3.10+ standard library only; no filesystem probing, network access, production operation or cluster permissions are needed. This is a complete-grid audit of supplied demand records, not an I/O generator, bandwidth benchmark or storage capacity forecast.

## Collect one comparable cohort

1. Define one shared accounting boundary, such as logical I/O submitted by a set of checkpoint writers to one storage namespace. Freeze workload builds, placement, checkpoint sizes and coordinated job schedule. If checking a different target or a physical device boundary, use a separate file and its own caps. Do not add logical application I/O to the same I/O observed again at the server.
2. Choose an absolute common start and uniform window length before collecting. Each record covers a half-open interval from the common start plus its zero-based index times the duration to the next boundary. Export increments over precisely that interval, not cumulative counters or peak values. A counter reset, wrap or truncated trace needs reconciliation or a missing cell, never an invented zero. A zero explicitly records known inactivity, not an unobserved process.
3. Record read bytes, write bytes and metadata requests at the same logical layer for all sources. Define exactly which metadata operations count: for instance creates, opens, stats, renames, unlinks or another negotiated subset. A service-side request can fan out behind one application operation; do not compare these counts as equivalent. Do not mix a client submission rate with a device completion rate. A completion-based grid can describe delivered work, but a saturated system may suppress measured completions below offered demand.
4. Decide how to align clocks and time stamps; check residual clock error against the window length. Do not align each job's own time zero and pretend jobs started together. For trace operations spanning boundaries, one explicit assignment policy (such as assigning known completed bytes to the completion window) is acceptable for *completed* demand; do not treat it as actual transfer timing. Split in-flight I/O across windows only when instrumentation supports that allocation. Replay with smaller windows or relative shifts where timing uncertainty affects the decision.
5. Agree on a qualified envelope in integer bytes/second and metadata operations/second for read, write and metadata respectively at the **same accounting layer and mix**. These are workload acceptance thresholds, not advertised link speed. If throughput degrades under mixed workloads, derive a more conservative joint gate from actual mixed-load trials before using it. Preserve separate p95/p99 latency, correctness, durability and restart gates.

For instrumentation, the [Darshan 3.5.0 utility reference](https://darshan.readthedocs.io/en/3.5.0/darshan-util/doc/darshan-util.html#guide-to-darshan-dxt-parser-output) documents POSIX and MPI-IO trace segments with per-operation rank, byte length and timing. Use the appropriate trace layer, avoid counting both, and establish completeness and cross-job timing outside this tool. DXT byte-transfer records do not by themselves supply a complete metadata-event trace. [IOR/mdtest 3.3 documentation](https://ior.readthedocs.io/en/3.3/) distinguishes bulk parallel-I/O benchmarks from metadata-rate tests; characterize each, then validate them together under representative load. References reviewed January 1, 2027.

## Input contract

| Field | Required meaning |
|---|---|
| `cohort` | Same non-sensitive run/replay identifier on every row |
| `window_ms`, `window_count` | Positive integer interval length in ms and total number of intervals |
| `sources` | Complete nonempty list of unique job/client identifiers at the chosen boundary |
| `caps_per_second` | Three nonnegative integer limits: `read_bytes`, `write_bytes`, `metadata_ops` |
| `rows[].cohort`, `source`, `window` | The cohort ID, one roster identity and a zero-based window index |
| `rows[].read_bytes`, `write_bytes`, `metadata_ops` | Three nonnegative integer increments, including explicit known-zero values |

Supply exactly one record for every source/window pair. The grid supports at most 100,000 cells. The script parses the local JSON before enforcing that grid limit; it is for trusted, bounded local files, not an untrusted upload service. Rows can be in any order. Unknown sources or windows, wrong cohort, duplicate rows or JSON keys, omitted fields and negative/fractional counts are rejected. If a valid cell is absent, the tool returns HOLD without calculating a purported complete peak. Retain the origin of each number, measurement layer, clock alignment, collection loss and the absolute window start separately. The tool cannot authenticate supplied counters. Use pseudonymous roster IDs and keep raw workload logs private.

For each metric, first add all source counts in each window, then take the largest total. Divide by the common duration in seconds. The tool also reports the sum of each source's independent maximum as a comparison upper bound on these recorded windows. On a complete grid the simultaneous peak cannot exceed that sum; it can be strictly lower. Neither value is guaranteed to bound unseen workloads or sub-window bursts. Exact rational division is reported as a string; a non-integer value is represented as a fraction. Cap comparisons use integer multiplication, so equality passes without rounding.

## Reproduce the known-answer calculation

The bundled fixture has two sources, three windows of 250 ms and explicit illustrative limits. The following command was run locally on January 1, 2027, on synthetic input; the numbers are not observed storage performance.

```console
$ python3 io-demand-envelope.py io-demand-fixture.json
```

The actual JSON result includes these three metrics:

| Metric | Simultaneous peak per 250 ms | Sum of individual peaks per 250 ms | Simultaneous peak per second | Limit per second |
|---|---:|---:|---:|---:|
| Read bytes | 9,000 | 9,000 | 36,000 | 40,000 |
| Write bytes | 18,000 | 21,000 | 72,000 | 60,000 |
| Metadata operations | 55 | 55 | 220 | 200 |

All peaks occur in window 1. The script reports `HOLD_CAP` and exits with status 1 because writes and metadata exceed their separate limits. This catches two simultaneous pressures while the read gate passes. It also demonstrates that summing independent write peaks would report 21,000 bytes instead of the actual fixture-window maximum of 18,000. Missing any row yields `HOLD_INCOMPLETE` with no peak. A valid full grid within all caps yields `PASS_DECLARED_GRID` and exit 0; malformed inputs return 2. The local unit suite passed six tests including 500 seeded synthetic grids compared with an independently recomputed rational-rate oracle. Nothing ran on a production storage system.

## Turn a HOLD into an engineering decision

- If caps are exceeded, keep the current production policy. In staging, stagger eligible checkpoint groups, adjust per-job concurrency or negotiate increased service capacity; repeat the identical case with revised inputs and check job completion plus verified restore. Do not prioritize storage by silently dropping checkpoints or compromising recovery requirements.
- If the grid passes, it only establishes that **the declared complete time grid and thresholds** are satisfied. Read/write and metadata queues can share resources; individual caps do not prove the joint load is feasible, nor any latency bound. Measure competing workloads with the actual layout, degraded paths, cache policy, and data correctness checks. Consider background scrub, rebuild, drain and maintenance windows separately.
- Include a controlled worst-case co-phasing case as well as normal staggered cohorts; short windows reveal bursts hidden by longer averages but may amplify clock or counter noise. Record multiple complete runs and report their maxima separately without splicing unrelated maxima into a fake measured run. Qualify the [matched checkpoint publication and restart tails](/writing/compare-checkpoint-tails-under-mixed-load/) and [capacity/retention envelope](/guides/checkpoint-capacity-envelope/) separately.
- Pair accepted I/O evidence with the [cluster acceptance guide](/guides/cluster-acceptance/), [IOR and metadata testing](/writing/ior-mdtest-parallel-storage/) and the [benchmark evidence integrity tool](/guides/benchmark-evidence-integrity/). Keep raw traces under your own access controls and never expose sensitive paths or user/job identities in public evidence.
