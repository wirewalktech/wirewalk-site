---
layout: post
title: "Benchmark rebuilds before buying denser storage"
seo_title: "HPC Storage Procurement: Benchmark Rebuilds Under Load"
description: "Wirewalk Analysis proposes storage acceptance tests for dense flash, covering chassis loss, repair traffic and workload latency."
summary: "Measure how much data a cluster must reconstruct when it loses a storage server, and what training and simulation jobs experience while it repairs."
date: "2026-12-18T08:00:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/benchmark-rebuilds-before-buying-denser-storage/
tags: [HPC, Storage, Benchmarking]
---

**Opinion.** Give a dense storage system credit for the rack space and power it saves only after it demonstrates that the cluster can repair a chassis-level failure under load. Packing more flash behind one set of controllers and uplinks increases the amount of data that can become unavailable together. Placement rules, spare capacity and the repair network determine how much of that exposure matters.

[Supermicro’s announcement](https://ir.supermicro.com/news/news-details/2026/Supermicro-Pioneers-Ultra-Capacity-20PB-Petascale-All-Flash-Storage-Server-for-AI-Data-Centers/default.aspx), covered in [Wirewalk Signal](/signal/2026-12-14/#hpc-ai-news-supermicro-announces-a-20-pb-raw-capacity-flash-server), puts up to about 20 PB of raw flash in a 4U server. The release lists hot-swappable drives and PCIe switch modules and three PCIe 5.0 ×16 expansion slots. Those are chassis specifications. A storage service built on that chassis will have its own protection overhead, network bottlenecks and repair behavior.

## Use the largest failure the storage policy promises to tolerate

Ask the supplier to show where copies or erasure-coded fragments actually land. Check placement across chassis and racks, and identify any shared switches or power paths. For each supported failure, get the amount of data that must be read and written, where it will go, and the usable free capacity needed to absorb it. Repeat the calculation at the planned operating fill level. A service may meet its placement rule when empty and have too little room to rebalance when busy.

In a representative acceptance environment, compare healthy operation with one drive absent and with an entire storage host absent. If the design promises rack-level tolerance, include that loss. Run the same jobs and identify the time when the last object or file regains its intended protection. Use the actual front-end and repair networks, including any bandwidth limits, and verify that repair completes while clients remain active.

## Give repair and client traffic separate acceptance targets

Use a checkpoint writer, a large sequential reader and the small-file or metadata mix the cluster actually runs. Record p95 or p99 checkpoint completion and read latency, job throughput, repair rate and time at reduced protection. Report the foreground workload at the configured repair throttle. A faster repair is of little value if it stalls training, while an overly conservative throttle can leave the cluster exposed into the next maintenance window.

Compare bids at the same **usable** capacity and protection policy. Require a repair window and a foreground latency target at the agreed fill level. If a denser system meets both, its smaller footprint has real value. If it misses either, the test shows whether it needs more network bandwidth, more spare capacity or smaller placement groups.
