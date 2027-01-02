---
layout: post
title: "Budget clock uncertainty before accepting one-way HPC fabric latency"
seo_title: "HPC Fabric Latency: PTP Hardware Clocks and Cross-Host Timing Evidence"
description: "Audit timing domains, hardware clocks and uncertainty before interpreting one-way fabric latency or merging distributed performance traces."
summary: "Keep elapsed-time measurements local when possible, and reject cross-host ordering claims that the clock evidence cannot support."
date: "2027-01-01T08:05:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/ptp-clock-uncertainty-fabric-latency/
tags: [HPC, Ethernet, PTP, Latency, Observability]
content_type: Technical guide
domain: High-speed networking
---

On a high-speed fabric, a cross-host timestamp difference can be smaller than the uncertainty of the two clocks. A trace that claims to distinguish a network stall from a storage stall needs provenance for both time sources. Precision Time Protocol (PTP) can support clock synchronization, but its presence on a node does not prove the accuracy of a particular application timestamp. This guide combines a passive diagnostic workflow with an original arithmetic fixture, not measured network latency.

## Identify the source of each timestamp

An application may read the host's system clock, monotonic timer or a device clock. A timestamp reported by a NIC can come from its PTP hardware clock (PHC); that clock is not necessarily synchronized to the host clock the process uses. The [linuxptp ptp4l manual](https://www.linuxptp.org/documentation/ptp4l/) documents available timestamping modes and the PHC relationship. The [phc2sys reference](https://www.linuxptp.org/documentation/phc2sys/) describes synchronization between participating clocks, including the PTP timescale and UTC relationship. Record which mechanism the measurement actually uses before collecting data.

Same-host monotonic durations for send/receive intervals and timed MPI exchanges remain preferable if they can answer the question. A sender's timestamp followed by a receiver's timestamp is fundamentally a different measurement from a sender's round-trip elapsed duration. A round trip does not by itself identify one-way latency; dividing it by two embeds an assumption about direction symmetry.

## Capture timing state without changing it

These are read-only inspection commands for a Linux node already provisioned with the site-approved linuxptp services. Select the actual data-path interface and record the installed version. Do not start a second time synchronization process, step clocks, write PTP management datasets or change the grandmaster assignment during measurement.

```bash
ethtool -T "$IFACE"
ptp4l -v
pmc -u -b 0 'GET PORT_DATA_SET'
pmc -u -b 0 'GET TIME_STATUS_NP'
pmc -u -b 0 'GET TIME_PROPERTIES_DATA_SET'
```

The [pmc reference](https://www.linuxptp.org/documentation/pmc/) documents Unix-domain-socket access and management IDs. The commands assume default socket and domain settings; for a site with another address, domain or transport-specific field, use its approved configuration. No receipt means unknown or inaccessible, not synchronized. Collect the existing daemon's logs and approved system-clock synchronization status over the same interval. Don't rely on a one-time offset value captured during idle operation.

Keep a mapping from logical interface to PHC and from PHC to the actual clock used by the measurement. Verify the timestamp facility reported by the driver is the one used by the capture. Record identity of the active grandmaster, relevant port states, offset estimates and intervening events such as grandmaster changes. Use independent calibration or a documented measurement-chain bound that includes asymmetry and sampling uncertainty; a daemon's offset estimate alone is not a guaranteed error bound.

## Compute a defensible latency interval

Let the observed receiver-minus-sender timestamp difference be `d`. If the absolute clock error bounds at the sender and receiver are `a` and `b`, a conservative interval for the actual elapsed duration is `[d - a - b, d + a + b]`. It also needs timestamp capture uncertainty, if that is not already included in the bounds. If the raw lower bound is negative, the clocks and acquisition method alone may be insufficient to establish the ordering of two events. If the measurement concerns known-causal send then receive, elapsed time cannot be negative, but clamping the result to zero does not make a precise measurement.

The following small integer-arithmetic fixture was executed locally in Python 3.12 on synthetic timestamps, with no PTP hardware or network timing measurement:

```python
def interval_ns(delta, sender_bound, receiver_bound):
    if sender_bound < 0 or receiver_bound < 0:
        raise ValueError("bounds must be nonnegative")
    error = sender_bound + receiver_bound
    return delta - error, delta + error

assert interval_ns(5000, 400, 600) == (4000, 6000)
assert interval_ns(500, 400, 600) == (-500, 1500)
print("2 synthetic uncertainty cases passed")
```

Those results are purely arithmetic. The 400 ns and 600 ns values are chosen inputs, not accuracy claims. A point estimate of 500 ns for the second test cannot justify a positive lower bound.

## Acceptance and fallback

Set the uncertainty budget before collecting measurements. Pair raw capture records with clock metadata and keep the same direction, packet size, endpoints, traffic pattern and timestamp acquisition method for candidate comparisons. Repeat under agreed load; mark windows with synchronization changes or invalid timestamp acquisition as inconclusive. Do not use PTP functionality or a vendor clock accuracy specification to replace actual end-to-end calibration. Compare observed improvement against both uncertainty and repeatability; if the improvement fits within these limits, the ranking is unsupported.

If the timing path fails validation, retain sender-local elapsed durations and aggregate throughput, not guessed one-way numbers. Leave the production timing configuration untouched and escalate to the time-service owner for an independently reviewed change. Related: [OSU microbenchmarks](/writing/osu-micro-benchmarks/) and [MPI layered test methodology](/writing/mpi-layered-test-methodology/).

Use the downloadable [cross-clock timing uncertainty audit](/guides/clock-interval-audit/) for bounded event manifests, directional correction intervals and inclusive pass/fail/indeterminate latency decisions.
