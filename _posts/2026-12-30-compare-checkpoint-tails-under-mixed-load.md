---
layout: post
title: "Compare checkpoint publication and restart tails under mixed load"
seo_title: "HPC Checkpoint Benchmark with Matched Mixed-I/O Trials"
description: "A matched-pair checkpoint benchmark measures publication, verified restart and failure under competing I/O. Includes an offline Python checker and synthetic fixture."
summary: "Capture matched checkpoint attempts, retain failed generations and score publication and restart against separate tail limits."
date: "2026-12-30T07:58:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/compare-checkpoint-tails-under-mixed-load/
tags: [HPC, Storage, Checkpointing, Benchmarking]
content_type: Benchmark methodology
domain: HPC storage and recovery
---

A checkpoint race can be over on the writer and still unresolved in the application. Measure two intervals separately. **Publication** starts at the checkpoint request and ends when the completion marker is visible and the documented durability acknowledgment has been received. **Restart** starts at a restart request and ends at the first validated next step. Use monotonic elapsed time for each interval. Avoid subtracting wall-clock timestamps from different hosts.

## Define the matched pair

Use an authorized, disposable staging dataset. Keep the checkpoint byte count, artifact layout, software build, node and target placement, cache procedure, and restart validation constant. For each pair, run one baseline and one run with a defined competing workload. Alternate or randomize the condition order to reduce warmup and drift. Separate cold and warm trials. Record host-side read tail, IO demand and application stalls alongside the paired log. The [mixed-path worksheet](/assets/lab-tools/mixed-path-checkpoint-acceptance.csv) covers the scenarios.

Set the maximum mixed-load publication and restart p95 before collecting data. The baseline provides the comparison. Assign a fresh intended generation to each attempt so a stale result is detectable. Log every attempt, including timeout or wrong generation, and retain the expected and restored identities for each run. Mark a row verified only when artifact completeness and the resumed application result have been verified through the supported path. The checker compares the recorded generations and timing. It does not inspect the underlying checkpoint files.

Use the same profile ID and payload size for the whole file. Pick the profile ID to identify the workload, stack and measurement protocol shared by the pair. Record the competing-load specification separately. A failed trial can leave timing fields blank. Keep it in the file. The checker rejects unmatched or duplicate trials, and any failed or stale-generation pair prevents a passing verdict.

## Run the offline checker against the fixture

Download [checkpoint-compare.py](/assets/lab-tools/checkpoint-compare.py) and [checkpoint-pairs-synthetic.csv](/assets/lab-tools/checkpoint-pairs-synthetic.csv) to the same directory. The script uses the Python 3.10+ standard library. The following command ran locally on synthetic records. Its timings are fixture values, with no GPU, filesystem, or production cluster measurement.

```console
$ python3 checkpoint-compare.py checkpoint-pairs-synthetic.csv --publish-p95-ms 280 --restart-p95-ms 470
Pairs recorded: 20; verified in both conditions: 20
Nearest-rank p95 across the same verified pairs, in ms
Phase         Baseline      Mixed      Delta      Limit  Status
Publication    195.000    273.000    +78.000    280.000  PASS
Restart        352.000    468.000   +116.000    470.000  PASS
Overall: PASS
```

The 20-pair minimum is a tool default. A nearest-rank sample p95 from 20 pairs uses the 19th ordered value, so treat it as descriptive and size a larger trial for contractual inference. The delta is the difference between the two sample p95s and does not estimate the p95 of within-pair deltas. Exit status 0 means the recorded gates passed, 1 means they failed, and 2 means the input or argument was rejected.

## Preserve the evidence needed for a decision

Save raw per-attempt records, phase definitions, stack versions, timing instrumentation and the independent restart check. The [CGIO author experiment](https://arxiv.org/abs/2612.42535) illustrates why save-path speed and end-to-end recovery require separate baselines. If the mixed gate fails, keep the established production path, isolate the slow interval in staging and repeat with one change. The [checkpoint handover analysis](/writing/test-cpu-gpu-storage-ownership-handover/) provides the corresponding acceptance contract.

For the companion demand-side check, use the [simultaneous I/O demand envelope](/guides/io-demand-envelope/) to preserve aligned per-job read, write and metadata increments. A passing demand screen does not replace the mixed-load publication and verified-restart tail gates above.
