---
layout: post
title: "Accept RoCE pause-storm containment before calling a fabric resilient"
seo_title: "Cumulus Linux PFC Watchdog: GPU Fabric Pause-Storm Acceptance"
description: "Verify per-port PFC watchdog behavior, lossless queue containment, transport recovery and unrelated-flow progress with matched staging scenarios."
summary: "Test the loss of service and the recovery boundary, not simply the presence of an enabled watchdog."
date: "2027-01-01T08:05:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/cumulus-pfc-watchdog-containment-acceptance/
tags: [RoCE, PFC, Ethernet, Networking, GPU, Reliability]
content_type: Technical guide
domain: High-speed networking
---

A RoCE fabric is designed to manage congestion without a persistent loss of service. But a paused priority that never resumes can spread backpressure beyond the original bottleneck. A watchdog that interrupts the resulting storm is a **containment** mechanism. It does not guarantee that the application completed correctly or that no packets were discarded. Treat it as part of the availability contract and test what happens to the affected and unaffected workloads. This guide references Cumulus Linux 5.10 specifically; it does not claim a measured storm or prescribe configuration values.

## Understand the watchdog's boundary

The [Cumulus Linux 5.10 QoS documentation](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-510/Layer-1-and-Switch-Ports/Quality-of-Service/) describes PFC watchdog behavior on lossless queues. During detection of persistent receive-side pause behavior, mitigation suppresses the relevant received pause processing and can drop new traffic destined for the affected egress queue. Normal PFC behavior is restored after the documented quiet condition. Link-pause behavior has broader scope than per-priority behavior.

This means a growing watchdog deadlock count and a subsequent return to a normal state could correspond to an interruption on the path, not a spotless transfer. In a distributed training or scientific job, the outcome also depends on retry and timeout behavior, collective progress and the application recovery protocol. A separate traffic class may share a fabric resource with the affected queue, so test this boundary instead of assuming independence.

## Inventory before touching any control

Use an authorized read-only switch session on a compatible Cumulus 5.10 system. Record physical switch port, ASIC and software release, peer port, QoS profile, priority-to-traffic-class mapping, relevant link-pause configuration and the original settings. Use the actual port and class rather than copying the placeholders into production commands. For a bond, inspect the physical member ports; the 5.10 watchdog control is per physical interface.

```bash
nv show interface "$PORT" qos pfc-watchdog
nv show interface "$PORT" qos pfc-watchdog status "$TRAFFIC_CLASS"
```

The commands expose operational and applied status and per-class deadlock evidence, where supported. See also the [NVUE QoS command reference](https://docs.nvidia.com/networking-ethernet-software/nvue-reference/Show-Commands/QoS/) and choose the release-specific syntax. Retain the raw outputs before and after a named interval and reconcile any restart or reset. Do not clear counters or toggle QoS merely to start from zero. Use the existing configured detection and recovery settings from the approved baseline; record them as properties of this configuration, not recommendations for another switch model.

## Design an authorized containment exercise

Do not generate a pause storm or change watchdog settings on an allocated or shared fabric. An actual fault scenario requires a separate, isolated topology approved by the network operator, with a bounded vendor-supported test mechanism. The test should keep management reachability out of the affected data path and stop on any unexpected impact. Begin with a passing ordinary workload; collect baseline pause and congestion telemetry under a matched offered load.

| Scenario | Observations |
| --- | --- |
| Ordinary congestion | Normal priorities and end-to-end progression within the agreed bound |
| Approved isolated fault exercise | Affected physical port, queue, watchdog observation and elapsed containment time |
| Neighboring flow | Unrelated traffic progress, error counts and latency during the same window |
| Recovery | When the expected configuration and path return; retained losses and retries |
| Application validation | Expected result identity, completion or documented safe restart, no silent divergence |

Use same-host elapsed timing for duration measurements, or a validated synchronized timebase when joining across switches and endpoints. Keep the same workload geometry as the baseline. Observe packet/error deltas on switches and endpoints alongside service progress. Do not discard a timeout from the record because the next run passed.

Interpret the combination of evidence. A pause count alone cannot quantify how long service stopped. A changed deadlock counter with no synchronized application signal does not establish actual job impact. An unaffected small control flow does not prove all neighboring workloads are isolated. Qualification should capture the intended traffic-class and route combinations.

## Make the recovery criterion explicit

Before the fault exercise agree on the maximum loss-of-service interval, unaffected-flow tolerance, accepted transport errors and application outcome. Require that the watchdog's recovery boundary is followed by verified traffic on the intended path and that affected work either completes with correct results or follows its supported restart contract. Stop on unexpected queue impact, inaccurate results, unbounded retries or a failure to re-establish the agreed baseline.

If settings are under evaluation, restore the exact saved supported configuration through the normal switch configuration mechanism and validate the operational/applied state after rollback. Do not leave a relaxed lossless policy in service following a failed test. A design that detects the fault but cannot meet the recovery bound has not yet passed operational acceptance.

Related: [RoCE congestion evidence](/writing/roce-congestion-ecn-pfc-investigation/), [ECMP fabric tests](/writing/ecmp-hash-entropy-gpu-fabrics/) and [physical-layer optic acceptance](/writing/qualify-gpu-fabric-optics-with-fec/).
