---
layout: post
title: "Diagnose ECMP hash polarization on a GPU leaf-spine fabric"
seo_title: "GPU Ethernet ECMP Hash Polarization: Flow Entropy and Uplink Tests"
description: "An acceptance methodology to separate limited flow entropy, route membership and congestion when GPU jobs leave leaf-spine paths underused."
summary: "A balanced topology does not imply balanced job traffic. Compare the routed path set, offered flow population and per-uplink deltas."
date: "2026-12-26T12:00:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/ecmp-hash-entropy-gpu-fabrics/
tags: [Ethernet, ECMP, RoCE, GPU, Leaf-Spine, Benchmarking]
content_type: Technical guide
domain: High-speed networking
---

An eight-way equal-cost multipath (ECMP) group can be correctly installed and still leave half its uplinks nearly idle during a distributed GPU job. Many implementations select a path by hashing fields of a flow; they do not split each flow evenly across every next hop. If a few long-lived flows dominate demand, different job placements or transport choices can create different collision patterns. The question is whether the workload can generate the entropy the design requires, not how many spines appear in the diagram.

This guide is for routed Ethernet training fabrics with flow-based ECMP. Adaptive routing, flowlet switching, link aggregation and InfiniBand routing require their own validation. Do not apply a flow-based expectation blindly to them.

## Determine which paths are actually eligible

For an affected source/destination pair, capture the live forwarding state, equal-cost next-hop members and their operational status. A routing-protocol database is insufficient: it may include a path that did not enter the actual forwarding table. Check both directions, intended routing domain, link speeds, and any configured unequal weighting. Confirm the specific ASIC, firmware and hash configuration with the operator.

For NVIDIA Cumulus Linux 5.11, the [ECMP guide](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-511/Layer-3/Routing/Equal-Cost-Multipath-Load-Sharing/) documents configurable header fields and resilient hashing for supported hardware. Those details are version/platform-specific; a QFX or EOS fabric requires its own forwarding and hashing documentation. The right outcome is a recorded configuration and path membership, not a prescribed universal hash setting.

## Establish a mathematical reference, not a measured result

For an idealized uniform independent hash with N equal paths and F equal-sized independent flows, a particular path remains empty with probability `(1-1/N)^F`. The expected number of occupied paths is therefore `N*(1-(1-1/N)^F)`. This is an occupancy model; it is not expected bandwidth, and does not capture flow-size skew, traffic weighting, adaptive routing or implementation-specific hash correlations.

The following Python 3 arithmetic is runnable on a workstation; it was executed locally with no fabric access.

```console
$ python3 - <<'PY'
n = 8
for f in (1, 4, 8, 16, 32):
    occupied = n * (1 - (1 - 1/n)**f)
    print(f"flows={f:2d} expected_occupied_paths={occupied:.3f}")
PY
flows= 1 expected_occupied_paths=1.000
flows= 4 expected_occupied_paths=3.311
flows= 8 expected_occupied_paths=5.251
flows=16 expected_occupied_paths=7.055
flows=32 expected_occupied_paths=7.888
```

Before testing, identify how the actual transport forms flows. The [MLNX_OFED 24.04 RoCE documentation](https://docs.nvidia.com/nvidia-mlnx-ofed-documentation-v24-04-0-6-6-0.pdf#page=103) explains that RoCEv2's UDP source port carries a flow identifier. This does not prove that a given job will generate independent entropy or that the switch includes that field.

## Run a controlled flow-population sweep

Use a reserved set of endpoints on an otherwise isolated test fabric; use an authorized transport benchmark or known application canary. First verify one endpoint pair at a conservative offered rate. Then vary the count of independent permitted flows while holding protocol, size distribution, destination set, placement, offered bytes and test duration reproducible. When changing concurrency, cap aggregate offered load to avoid conflating increased entropy with newly introduced saturation. Separately repeat with different documented endpoint pairings and the actual training workload's communication pattern.

For each interval capture per-uplink bytes in the same direction, drops, congestion/queue indicators, interface state and actual path membership. Do not clear counters on shared devices. Calculate deltas across the same time window and exclude resets. A FEC or physical-layer issue needs its own evidence; a packet queue issue is not by itself proof of hash polarization.

| Observation | Most useful next experiment |
| --- | --- |
| Next-hop membership smaller than intended | Restore design-consistent forwarding in staging before changing entropy. |
| All paths installed; low-flow test occupies few | Increase independent tuples at fixed offered rate; compare repeated pairings. |
| A few uplinks dominate large messages even with more flows | Measure byte distribution per flow and destination, not just flow count. |
| All paths busy but one downstream receiver saturates | Reproduce incast to the receiver at fixed path membership. |
| Flow distribution changes after one path is removed | Test the approved failure/recovery contract; distinguish intended remap from broken forwarding. |

## Acceptance and rollback

Set acceptance against agreed workload-level completion, per-uplink utilization and tail latency, with correctness and sustained availability. No fixed uniformity threshold is appropriate for every flow distribution. Save the hash-field/mode configuration and change only one variable in staging. Changing a production hash policy can move flows and cause unintended transient behavior; resilient hashing can alter membership-change behavior but is not a guarantee of zero application disruption. Test withdrawal and restoration only in an approved isolated failure exercise and restore the original supported settings if criteria fail.

A design review should request the path inventory and a distribution matrix across workload sizes, placements and route states, alongside NCCL or MPI job timing. This complements [multi-rail MPI](/writing/mpi-multirail-multileg/) and [collective benchmark validation](/writing/nccl-tests-collective-bandwidth/). It does not replace them with a theoretical occupancy calculation.

[More in the HPC engineering field library](/guides/engineering-field-library/#fabric-storage).

Related engineering method: [Qualify LACP member loss against HPC storage service requirements](/writing/hpc-lacp-storage-service-admission/).

Related planning tool: [HPC fabric route capacity audit](/guides/fabric-route-capacity-audit/) checks a declared traffic matrix and explicit path assignments without asserting that a real hash distribution follows them.
