---
layout: post
title: "Reject misleading CPU counter comparisons caused by perf multiplexing"
seo_title: "Linux perf Counter Multiplexing: Qualify HPC IPC and Cache Metrics"
description: "Use small simultaneous event groups, stable CPU placement and coverage diagnostics to decide whether a perf stat comparison actually supports an HPC tuning claim."
summary: "Make counter availability and simultaneous measurement part of CPU performance acceptance rather than relying on ratios from scaled estimates."
date: "2027-01-01T07:59:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/perf-counter-multiplexing-qualification/
tags: [Linux, perf, CPU, PMU, Benchmarking, HPC]
content_type: Benchmark methodology
domain: CPU and memory infrastructure
---

An HPC CPU tuning report that claims improved instructions per cycle or lower cache misses can be mathematically precise while relying on observations collected during different phases of execution. CPU performance monitoring units (PMUs) have finite counter slots. Asking for too many events can cause the kernel to time-share them, and a tool can scale the result to estimate what would have been counted over the complete interval. That estimate may be unreliable when an iterative solver alternates sparse assembly, computation and MPI synchronization.

The Linux [perf_event_open interface](https://man7.org/linux/man-pages/man2/perf_event_open.2.html) exposes enabled and running times for this reason. When an event group is scheduled together, its events cover the same interval, making ratios more meaningful for that observed interval. A group too large for the hardware may not run at all. The [perf stat manual](https://man7.org/linux/man-pages/man1/perf-stat.1.html) describes group syntax, output and scaling controls. The staging examples use documented Linux perf interfaces and require the locally packaged tool's option check; neither actual hardware counters nor a solver were run for this guide.

## 1. Define a stable measurement scope

Select one node type, processor model, firmware and SMT policy. Retain the exact application build and input, rank/thread placement, realized work and numerical correctness result. Count a reproducible single-rank phase first. For a hybrid CPU design, use a consistently pinned core class and the relevant PMU event names; a hardware event with a familiar alias can represent different behavior across families.

Run only inside an allocated staging environment. Do not use system-wide sampling, read another tenant's processes or lower perf security settings. The [kernel perf security guide](https://docs.kernel.org/admin-guide/perf-security.html) explains the data exposure implications and permission model. If unprivileged measurement is denied, obtain the site-approved mechanism or mark PMU evidence unavailable.

```bash
uname -r
perf --version
perf list
lscpu -e=CPU,CORE,NODE
grep Cpus_allowed_list /proc/self/status
cat /proc/sys/kernel/perf_event_paranoid
```

These commands collect inventory only. The user's workload must have permission for the events and the resulting files should be stored as research infrastructure test evidence, not disclosed when they reveal confidential configurations.

## 2. Narrow the event group

Use a small pair of user-space events for an instructions-per-cycle investigation. Ensure `CPU` denotes one allowed logical CPU and the test command is configured for a single worker. The command `./solver --validation-case` stands for the site's own deterministic test executable and arguments.

```bash
taskset -c "$CPU" perf stat -x ';' -o compute-pair.csv \
  -e '{cycles:u,instructions:u}' -- ./solver --validation-case
taskset -c "$CPU" perf stat -x ';' -o cache-pair.csv \
  -e '{cache-references:u,cache-misses:u}' -- ./solver --validation-case
```

Check the event support on the actual CPU and the CSV column layout on the installed perf revision. The generic cache events do not imply a particular cache level or byte count. Compare each pair as a co-scheduled group; do not assemble a phase-sensitive ratio from independent runs. Repeat the matched tests with identical placement and input, alternating the candidate and original configurations to reduce drift.

Preserve the runtime coverage fields and unsupported/not-counted indications. Investigate a group that cannot be scheduled by splitting the question into more focused runs, not by silently accepting a malformed ratio. Near-full coverage is preferable, but even full coverage cannot establish that a PMU event is the correct proxy for the scientific question.

## 3. Examine the scaling assumption

If counts are read directly from the perf events API, a common estimate for multiplexed events is the raw count multiplied by enabled time divided by running time. It is undefined if running time is zero. The kernel's two times measure event availability, not whether the skipped intervals had the same event rate. A perf command that has already scaled counts must not be scaled again. The following tiny arithmetic fixture demonstrates that a high-activity unmeasured phase can defeat uniform-time scaling.

```python
# Synthetic counter values; no CPU measurements.
raw, enabled, running = 100, 10, 5
scaled = raw * enabled / running
true_count = raw + 900
assert scaled == 200 and true_count == 1000
print(f"uniform-time estimate={scaled:g}; constructed total={true_count}")
```

The exact Python snippet ran locally on January 1, 2027, under Python 3.12.16; its assertions passed and it printed a uniform-time estimate of 200 versus the constructed total of 1,000. The numbers are synthetic by construction. The difference demonstrates the hidden assumption, not a measured degree of PMU inaccuracy.

## 4. Establish an acceptance decision

Specify the coverage requirement in advance for each relevant pair and keep a record of any rejected sample. Use simultaneous groups for ratios and select a known-good reference run. Require matched successful work, wall time and repeatability independently of hardware counters. If only the ratio changes while elapsed scientific work is unchanged, treat the counters as a diagnostic lead rather than an operational gain.

Keep the prior profiling command and performance configuration as rollback. No kernel settings need to be changed for the diagnostic. When comparing architectures, validate the exact model-specific event definitions and avoid claiming that unlike PMU events are directly comparable. Related reading: [Intel VTune and PCM](/writing/intel-vtune-pcm-core-cache-memory-analysis/), [AMD CPU sampling](/writing/amd-uprof-ibs-core-cache-numa-analysis/) and [blocked-pair benchmark design](/writing/test-hpc-benchmarks-with-blocked-pairs/).
