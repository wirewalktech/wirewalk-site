---
layout: post
title: "Use Darshan DXT to find I/O tail latency hidden by aggregate bandwidth"
seo_title: "Darshan DXT HPC I/O Tracing: Per-Rank Read and Write Tail Latency"
description: "A bounded Darshan 3.5 procedure for separating rank-local I/O duration, operation size, timing windows and storage-side evidence."
summary: "A fast aggregate bandwidth score can coexist with one rank repeatedly holding up the next collective. Trace the application's actual I/O calls."
date: "2026-12-26T12:00:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/darshan-dxt-storage-tail-latency/
tags: [Darshan, DXT, HPC, MPI-IO, Parallel Storage, Benchmarking]
content_type: Technical guide
domain: Scientific computing storage
---

If a large training checkpoint or simulation write pauses while the last rank finishes, average storage throughput can conceal the problem. An aggregate I/O rate tells you nothing about the distribution of individual calls or about which rank blocks the next phase. Capture a limited trace of actual application I/O, then correlate the troublesome intervals with client and target telemetry.

This guide uses the documented Darshan 3.5.0 runtime and utility interfaces. Darshan's [extended tracing capability](https://darshan.readthedocs.io/en/3.5.0/darshan-runtime/doc/darshan-runtime.html) can record detailed POSIX and MPI-IO read/write operations with opt-in instrumentation and bounded memory. It is distinct from the normal aggregate instrumentation and from IOR storage microbenchmarks. The [3.5.0 parser documentation](https://darshan.readthedocs.io/en/3.5.0/darshan-util/doc/darshan-util.html) explains trace columns and organization.

## Reserve and bound the experiment

Choose a reproducible checkpoint or read phase in a dedicated reservation with representative input, rank layout, software environment, MPI library, dataset layout and storage pool. First collect a normal non-DXT application run to estimate instrumentation impact, then enable DXT only for the selected run. Follow the cluster module and launch integration documented for the installed Darshan/MPI stack; the environment variable alone does not instrument an application that has no compatible Darshan runtime.

Use a bounded job time and approved log directory. Trace data contains path and host information; retain it in a restricted location. The documented default DXT trace memory limit is 2 MiB per module; as a result, a high-operation-count trace can be incomplete. Estimate collection size, check trace coverage and relevant warnings, and do not compare an apparently complete trace to a truncated one.

```bash
export DXT_ENABLE_IO_TRACE=1
# Launch the preapproved workload with the site's Darshan runtime enabled.
# After the job, identify the actual completed Darshan log.
: "${DARSHAN_LOG:?set the authorized log path}"
darshan-dxt-parser "$DARSHAN_LOG" > dxt-trace.txt
```

Use a new controlled working directory for the exported trace so the redirection cannot overwrite a prior capture. Run the utility matching the log format. Its output is grouped by file, rank and module and records operation lengths and start/end timestamps. POSIX and MPI-IO rows can describe different layers of the same logical work; do not add their bytes or counts into one throughput number.

## Compare like-sized operations within each phase

Create a normalized table for **one layer** and file/workload scope with rank, direction, operation size, start/end times and duration. Analyze read versus write separately, and retain actual length classes. A 4 KiB operation and a 16 MiB operation are not comparable samples of the same expected service time. Report sample count, byte distribution and percentiles for each bucket, plus distributions by rank. Per-rank totals of overlapping calls are CPU/API elapsed durations, not necessarily application wall-clock duration.

The following actual terminal run uses invented duration values solely to verify the nearest-rank percentile arithmetic. It is not a trace or a measurement of Darshan, a filesystem or an accelerator.

```console
$ python3 - <<'PY'
import math
samples = {
    "rank0": [2, 2, 3, 3, 4, 4, 5, 5, 6, 6],
    "rank1": [2, 2, 3, 3, 4, 4, 5, 5, 6, 72],
}
for rank, durations in samples.items():
    values = sorted(durations)
    def p(q):
        return values[math.ceil(q * len(values)) - 1]
    print(f"{rank} n={len(values)} p50={p(.5)}ms p95={p(.95)}ms max={max(values)}ms")
PY
rank0 n=10 p50=4ms p95=6ms max=6ms
rank1 n=10 p50=4ms p95=72ms max=72ms
```

Here the medians are equal but one group contains a long call. Ten values do not establish a stable p95; on real workloads report sparse buckets as such and repeat runs with many comparable samples. A percentile is not a count of delayed steps, so match the trace to the application's phase boundaries and wall-clock critical path separately.

## Distinguish where the delay occurs

A long POSIX write can reflect client-side queuing, buffer availability, locking, transport, or storage service time; a short buffered write does not prove durable persistence. MPI-IO calls may include communication or collective coordination. A storage-side histogram, if exposed by the vendor, covers a different measurement boundary from the application call.

Use the same authorized time windows to gather client queue/fabric counters, server/target load and per-device operation statistics. Darshan timestamps are relative to application start; align the trace with job timestamps and synchronized infrastructure clocks, preserving uncertainty in cross-host ordering. Compare ranks sharing a node, ranks using the same storage path, and the slow path versus a near-matched healthy path. Check whether long operations line up with checkpoint barriers or other workload changes.

| Observation | Investigate next |
| --- | --- |
| One rank repeatedly slow at similar length | Its client locality, path, file layout or scheduling. |
| Every rank slows within the same phase | Shared storage or fabric saturation, metadata locking, barrier effects. |
| MPI-IO tail grows without corresponding POSIX tail | MPI coordination, collective buffering or file view semantics before blaming devices. |
| Application API tail and target tail coincide | Correlated client/server evidence; still isolate competing workloads and queues. |

Turn off tracing (or restore the pre-test job environment) after the bounded runs. Accept a proposed change only when the target workload's elapsed time and correctness improve under matched conditions, with no unexplained trace gaps or regressions elsewhere. Use [IOR and MDTest](/writing/ior-mdtest-parallel-storage/) for separate controlled filesystem capacity measurement; do not replace end-to-end job evidence with a single synthetic result.

[More in the HPC engineering field library](/guides/engineering-field-library/#fabric-storage).
