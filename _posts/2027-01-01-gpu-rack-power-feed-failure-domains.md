---
layout: post
title: "Audit GPU rack power-feed failure domains before accepting redundancy"
seo_title: "GPU Rack A/B Power Redundancy: DGX PSU Mapping and Failover Acceptance"
description: "Map supply groups, upstream power domains and vendor-supported degraded modes before specifying continuous GPU capacity or signing rack acceptance."
summary: "Distinguish a surviving BMC, a running reduced-power system and a fully accepted workload after a failed feed."
date: "2027-01-01T08:05:00-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/gpu-rack-power-feed-failure-domains/
tags: [GPU Infrastructure, Data Center, Power, DGX, Reliability, Acceptance Testing]
content_type: Reference architecture
domain: Data center infrastructure
---

Two rack power paths are not automatically two independently survivable compute paths. The exact supplies connected to each path, supported system power modes, upstream common dependencies, and workload objectives determine what redundancy means. A machine that keeps its management controller reachable after an interruption may not be serving scientific compute. Define evidence for that distinction before procurement or commissioning.

This is a documentation and tabletop acceptance method, not electrical work or a measured failure test. Live power isolation, capacity certification, switching and electrical modifications are prohibited by this procedure; only qualified facilities and vendor personnel working under the site's approved safety and commissioning plan can authorize them.

## Read the platform-specific redundancy statement

Do not infer the operating limit from the number of visible supplies. The [DGX B200 system introduction](https://docs.nvidia.com/dgx/dgxb200-user-guide/introduction-to-dgxb200.html) describes six supplies in a five-plus-one arrangement and a reduced-performance mode following certain power-supply losses. The associated [B200 power-capping guide](https://docs.nvidia.com/dgx/dgxb200-user-guide/power-capping.html) explains the controlled configuration required for an N+N operating arrangement. Treat that as a configuration-specific contract, not an invitation to choose a cap yourself.

By comparison, the [DGX B300 system guide](https://docs.nvidia.com/dgx/dgxb300-user-guide/introduction-to-dgxb300.html) identifies different AC power-supply and DC busbar versions; the AC model's documented arrangement is N+N. One model's support statement cannot be copied to another model, rack, or firmware. Ask the vendor to identify the exact chassis and delivered power option and the permitted surviving-supply configurations for the intended operating mode.

## Trace each supply to an approved upstream domain

Make an as-built table with supply location and serial or component ID, outlet mapping, power distribution equipment, upstream failure domain, approved operating configuration and source of the record. Ask the facilities owner to identify common equipment between apparently separate feeds. A connection marked A or B is a label, not proof of source independence. Include network and storage equipment and cooling dependencies if the procurement objective is complete workload continuation rather than server survival.

The [DMTF Redfish data model specification DSP0268 2026.1](https://redfish.dmtf.org/schemas/DSP0268_2026.1.html) describes power-subsystem, power-supply and power-supply-metrics resources and the links among them. Discover the service's supported chassis resource and follow the advertised links rather than assuming a vendor-independent URI. Where available, collect individual supply input or output readings, health, measured redundancy state, power-limit condition and sensor timestamp or provenance through the site's read-only inventory client. Protect credentials and internal hardware identifiers. A missing field is unknown, not a zero reading.

Reconcile supply records with the facility's metered outlet and distribution evidence. Use the approved telemetry sources, their refresh interval and calibration limits. Host and facility readings may have different boundaries and timestamps. Do not sum overlapping subcomponent measurements as though they were independent loads.

## Model fault scenarios as distinct contracts

Use the as-built mappings to answer a tabletop question: which supply IDs remain if each named fault takes out every component downstream of its boundary?

| Boundary | Contract to evaluate |
| --- | --- |
| Individual supply | Supported failure configuration and planned replacement |
| Distribution unit or complete feed | Actual surviving group and independent upstream dependencies |
| Shared upstream component | Whether both nominal feeds or other critical services are lost |
| Rack support systems | Cooling, management, switching and data-path continuity |
| Restored service | Correct workload progress and return to original operating limits |

For each modeled state, have the platform and facility owners certify that its supported surviving configuration is compatible with the requested operating mode. Do not derive that approval from arithmetic using PSU nameplate ratings. Even where degraded computation is supported, a lower system power limit or changed performance can invalidate a capacity promise.

## Establish workload-level acceptance

A later test on approved dedicated equipment should compare workload correctness and useful throughput against an agreed baseline while the authorized commissioning team controls the event. Specify whether the objective is uninterrupted full performance, continued reduced-capacity service, or a controlled checkpoint and recovery. Each is a different contract. Retain upstream and server telemetry, device status, original cap and configuration, workload result and elapsed service interval. The test boundary and timestamp source must be aligned before making a correlation claim.

Do not accept a management ping or a green BMC icon as proof of training, simulation or inference continuity. Require validated workload progress and the facility and platform owners' confirmation of the post-event restored configuration. If the evidence does not support the claimed operating mode, leave the redundancy claim unaccepted; revert to the previously approved supported system and admission limits, with the facilities owner in control of any physical remediation. Escalate immediately if the actual installation differs from approved drawings.

Related: [GPU rack cooling boundaries](/writing/observe-liquid-cooled-gpu-rack-boundaries/), [rack-power envelope acceptance](/writing/compare-gpu-configurations-under-a-power-budget/) and [power commissioning by phase](/writing/buy-ai-cluster-power-by-commissioned-phase/).
