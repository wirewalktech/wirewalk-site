---
layout: resource
title: "HPC cross-clock timing uncertainty audit"
seo_title: "HPC Cross-Clock Event Latency and Timing Uncertainty Audit"
description: "Audit conservative event-time and latency intervals across clocks with an offline Python tool, explicit calibration assumptions and tested synthetic controls."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable timing evidence tool
permalink: /guides/clock-interval-audit/
---

A trace collected across nodes, NICs, GPUs and storage servers may contain precisely formatted nanosecond timestamps that do not share a timebase. When a latency limit is of the same order as calibration uncertainty, sorting those timestamps can invent a causal sequence or turn an ambiguous observation into a procurement pass. This tool converts explicitly supplied event-time uncertainty bounds to a common reference, then tests elapsed-time intervals against predeclared inclusive limits.

Download the [Python clock interval audit](/assets/lab-tools/clock-interval-audit.py), [synthetic evidence fixture](/assets/lab-tools/clock-interval-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). Python 3 standard library only; no access to hosts, clocks, packet capture, scheduler, network or hardware. The audit cannot obtain a calibration bound, identify a device clock or prove a clock is synchronized.

## Establish the clock evidence contract

The [Linux clock_gettime(3) manual](https://man7.org/linux/man-pages/man3/clock_gettime.3.html) distinguishes the settable real-time clock from monotonic clocks, including clock values and time adjustments. The [NTPv4 specification, RFC 5905](https://www.rfc-editor.org/rfc/rfc5905.html) defines synchronization distance and estimates of delay and dispersion. These illustrate different timing sources and uncertainty inputs, not an accuracy guarantee for a distributed application. A clock's advertised resolution is not accuracy. A reported offset at one sampling point does not necessarily bound the offset at another event, especially across a clock step, time-source transition, device reset or network asymmetry.

Establish the time reference and anchor, scale and units, capture location, direction of correction, bounded error across the observation period, and calibration identity for every event. If the clock is a device-local cycle counter, convert it into nanoseconds by a defensible external procedure first; raw cycles, incomparable epochs, PTP timescale versus UTC, and unsynchronized monotonic counters from separate boots must not be subtracted directly. Read the [fabric timing qualification](/writing/ptp-clock-uncertainty-fabric-latency/) for read-only PTP inspection, separate capture and synchronization error, and local elapsed-time alternatives. Do not step clocks or introduce a time synchronization daemon on a shared cluster for this test.

Record timestamps relative to a declared common anchor. The nominal value may have a residual offset; the input correction interval must use **reference minus reported** sign convention. A positive correction shifts the event later on the common reference. The input capture uncertainty is a nonnegative symmetric worst-case bound that expands both ends of the corrected interval. Use component bounds without double-counting uncertainty already included in the correction. Treat bounds as conditional on the validity of the evidence and calibration; they are not normal-distribution confidence intervals. If no defensible bound exists, hold the evidence outside the tool rather than supply zero.

## Manifest and decision semantics

| Field | Meaning |
| --- | --- |
| revision, reference | Short sanitized identifiers for evidence revision and common anchor/scale |
| events | 1–2048 unique event records |
| id, clock, calibration | Short sanitized event, clock domain and externally reviewed calibration identifiers |
| reported_ns | Integer nominal event coordinate relative to the common anchor |
| offset_low_ns, offset_high_ns | Inclusive lower and upper reference-minus-reported correction, in ns |
| capture_uncertainty_ns | Nonnegative symmetric capture uncertainty, in ns |
| checks | 1–4096 pair contracts with unique IDs, start and end event IDs |
| minimum_ns, maximum_ns | Nonnegative inclusive acceptance interval for end-minus-start |

Use identifiers that disclose no workload, customer or host identity; the syntax check does not detect sensitive names. Input files are bounded to 262,144 bytes; each declared integer magnitude is at most 2^60 ns. Python integer arithmetic is exact. Invalid shape, missing event, reversed bounds, unknown fields, duplicate JSON keys/IDs, booleans in numeric fields and self-pairs are rejected.

Event A has interval [a0,a1] and B [b0,b1]. The conservative interval for B minus A is [b0−a1,b1−a0]. This is a rectangular enclosure: it makes no assumption of statistical independence and does not exploit correlated clock errors or shared calibration. It may be wider than the true feasible set. If A and B are known to use the same monotonic clock, a local elapsed-time measurement with its own uncertainty often provides a tighter result. The tool deliberately does not infer cancellation from matching clock labels, enforce causal chains, estimate drift or solve jointly feasible assignments across checks.

A declared pair **passes** only if its entire conservative interval is within the acceptance contract; **fails** only if the interval is disjoint; otherwise it is **indeterminate**. A negative possible duration may make ordering indeterminate, rather than establish that the events happened out of order. A fully negative interval conflicts with a nonnegative duration contract, conditional on the same assumptions. Do not clamp negative values to zero merely to make a check look better. The decision is about declared timing evidence, not measured service health or root cause.

Exit 0: all pair intervals pass and are eligible for further review. Exit 1: at least one fails or is indeterminate. Exit 2: invalid input. The utility reports all pairs and all event intervals; a passing subset cannot hide uncertainty of the other pairs. It is not a tool for computing a percentile or an end-to-end latency guarantee.

## Local known-answer control

```text
                       acceptance interval [0,5000] ns
fast        [3350------------4350]              PASS
border                 [4450------|-----5450]    INDETERMINATE
late                              |     [7350---8350] FAIL
near       [-550---0---450]                     INDETERMINATE
```

The schematic is not to scale. The supplied manifest contains one synthetic send event and four independent alternative receive observations; they are not four deliveries of a real packet. All nominal timestamps, offsets and capture bounds are invented design inputs. The event intervals are [9850,10250] ns for the send and [13600,14200] for the first receive, giving [3350,4350] ns for the pair.

```console
$ python3 clock-interval-audit.py clock-interval-fixture.json
```

Actual selected fields from the local synthetic run on January 2, 2027:

| Pair | Lower bound ns | Upper bound ns | Result |
| --- | ---: | ---: | --- |
| fast | 3350 | 4350 | pass |
| border | 4450 | 5450 | indeterminate |
| late | 7350 | 8350 | fail |
| near | -550 | 450 | indeterminate |

Overall status: hold; exit 1. Five automated tests check the fixture, exact inclusive boundaries, invalid inputs, duplicate JSON keys and oversized input, CLI exit statuses, and 1,000 seeded small-coordinate cases compared with an independently enumerated set of integer correction and capture combinations. No fabric measurement was performed.

## Use in an acceptance decision

1. Predeclare message or operation identity, timing contract, measurement boundaries, test cohort, workload and path, and required latency interval. Record both endpoints' clock domains, capture positions and separate calibration evidence. Where elapsed time can be measured locally, use that before introducing cross-clock uncertainty. Avoid inferring one-way latency by dividing round-trip time without a justified symmetry model.
2. Work in an isolated qualification setting with harmless bounded workload and approved read-only timing observation; capture an independent matched event manifest, retaining missing and duplicate observations separately. A missing event isn't zero latency. Bind each calibration version to the exact clock epoch, device configuration and measured interval. Reject any clock step, unqualified time source or unexplained discontinuity; preserve failed runs and collect a new explicitly qualified interval.
3. Run the offline audit against the frozen manifest. If a check is indeterminate, improve calibration or use an alternative measurement chain; do not change the acceptance threshold after observing a result. If disjoint, investigate scope, event identity and clock evidence before diagnosing the physical path. Repeat on positive and negative controls and retain the full report, not just the minimum or a mean.
4. For a procurement or release decision, use a separate matched workload measurement of the physical fabric, runtime queues and completed valid work. Evaluate the distribution and tail of latency at the intended concurrency; each interval in this tool is per pair, not a sample-size plan or percentile estimator. Track protocol retries, missing completions, counter resets, topology, link rate, switch and firmware state. For a throughput or scaling gate, measure actual useful accepted work by the relevant end-to-end denominator.
5. If evidence is invalid or a candidate regresses, hold the change and restore the prior versioned measurement or qualified workload configuration in the isolated setup. The audit itself makes no changes or writes to the source log. Retain the original time evidence and the exact manifest; correcting a calibration should produce a new revision rather than silently overwriting the prior report.

Complement this with the [HPC admission timestamp audit](/guides/admission-timestamp-audit/) for complete workload cohort accounting and the [workflow critical path audit](/guides/workflow-critical-path-audit/) for duration dependencies without treating modeled times as observed data. The [engineering field library](/guides/engineering-field-library/) provides further qualification resources.
