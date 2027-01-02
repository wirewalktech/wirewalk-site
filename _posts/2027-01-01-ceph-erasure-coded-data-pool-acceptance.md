---
layout: post
title: "Qualify Ceph erasure-coded data pools for HPC scratch and checkpoint storage"
seo_title: "Ceph Erasure Coding for HPC: Capacity, Write Tails and Recovery Tests"
description: "Compare replicated and erasure-coded Ceph data pools using matched HPC workloads, CRUSH failure domains, recovery pressure and result validation."
summary: "Estimate capacity separately from recovery behavior, then qualify the actual data path and workload before choosing pool protection."
date: "2027-01-01T08:05:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/ceph-erasure-coded-data-pool-acceptance/
tags: [Ceph, CephFS, RBD, Storage, Erasure Coding, Benchmarking]
content_type: Technical guide
domain: HPC storage and recovery
---

A scientific storage design can have a convincing raw-capacity calculation and still be the wrong place for thirty thousand processes to publish checkpoints. Erasure coding distributes an object's data and redundancy across multiple shards. It can lower raw capacity overhead versus replication, but a workload's update size, placement, recovery traffic and acknowledgement semantics determine whether the usable capacity comes with acceptable service quality. This guide uses Ceph Squid (19.x) documentation as its interface reference and proposes staging tests; no Ceph benchmark or hardware failure test was executed.

## Start with the actual pool contract

The [Squid erasure-code documentation](https://docs.ceph.com/en/squid/rados/operations/erasure-code/) distinguishes complete object writes from overwritten ranges. On BlueStore, an erasure-coded data pool can support partial overwrites when the corresponding pool feature is enabled. CephFS and RBD require separate replicated metadata because an EC pool does not provide OMAP support. This matters when comparing file create/delete traffic with data throughput: they may stress different pools. Do not infer the backend from a mount path alone or assume an object-store workload predicts a CephFS workload.

For an illustrative scheme with four data shards and two parity shards, the idealized raw storage factor is 6/4 = 1.5. A 100 TB logical corpus therefore accounts for 150 TB of data-plus-parity in that simple model, versus 300 TB with three replicas. Those values omit allocation, metadata, small-object overhead, compression, free reserve and recovery headroom. They are planning arithmetic, not a storage quote or usable-capacity measurement.

The [Squid erasure profile reference](https://docs.ceph.com/en/squid/rados/operations/erasure-code-profile/) and CRUSH rule determine placement across failure domains. Six shards on six disks in one failure domain do not have the same availability as six independently placed shards. Recoverability of data and ability to continue client I/O during degraded placement are separate requirements.

## Record the current configuration

Use a read-authorized Ceph identity from an administration endpoint. The pool and profile values below are shell variables populated with actual approved names. These queries do not create or change pools; refer to the [Squid command reference](https://docs.ceph.com/en/squid/man/8/ceph/) for supported syntax.

```bash
ceph --version
ceph -s
ceph df detail
ceph osd tree
ceph osd pool ls detail
ceph osd pool get "$EC_POOL" all
ceph osd erasure-code-profile get "$EC_PROFILE"
ceph osd crush rule dump
```

Retain OSD backend and software inventory, device classes, network paths, placement group state, pool minimum-size configuration, the replicated metadata pool's identity and the client protocol/version. Record disk fill and physical failure-domain placement. Sanitize internal addresses and identifiers if the report leaves the organization. If an expected option is absent or disallowed, report the unknown rather than substituting a value.

Confirm that an existing or newly provisioned **disposable** staging filesystem or RBD image uses the candidate data pool and a supported replicated metadata arrangement. The commands above establish properties of the named pools, not the path used by a particular client file.

## Benchmark two distinct service obligations

Use the same client hardware, software versions, network placement, offered rate, workload bytes and verification policy. Run separate cases; only change the pool protection scheme. Use a protected synthetic dataset that is large enough to control cache effects, and retain all timeouts.

| Case | What changes | Required evidence |
| --- | --- | --- |
| Bulk file creation | Newly written large sequential regions | Verified bytes and sustained throughput after warm-up |
| Updates to existing data | Application-representative partial-range sizes and alignment | Write latency distribution, physical resource use and final content |
| Shared metadata pressure | Same data traffic with concurrent file creates or lookup pressure | Metadata tail and completion time, separate from data bandwidth |
| Authorized degraded staging | Matched load with a vendor-approved single-domain failure exercise | Client progress, failed operations, recovery interval and verified payload |
| Post-recovery repeat | Same workload after health and placement normalize | Match pre-fault correctness and agreed performance tolerance |

Record wall-clock duration from the real application's point of view as well as bytes per second. In each case store the intended content hash manifest or a scientific known-answer test before declaring the transfer correct. A faster run that reopened an incomplete checkpoint fails.

## Operate within the recovery boundary

Recovery testing belongs to a separately approved maintenance window on a disposable cluster, never an arbitrary OSD shutdown in a live service. Have the cluster operator review the actual CRUSH placement, spare capacity, outstanding recovery and failure state. Capture the health and placement state before a test and after recovery. Halt at any unexpected data unavailability, correctness error or exceeded service objective. Do not reduce `min_size`, remove data protection or change the profile of an existing pool just to make an acceptance exercise pass.

If the candidate cannot meet the same service target, leave the existing replicated pool as the rollback target and stop admitting new work into the candidate. Any migration needs an independent verified copy, an explicit cutover and retained rollback path; it is not an in-place erasure-profile conversion. Choose protection by total useful capacity **at a measured service target**, not by a shard ratio.

Related: [storage engine latency curves](/writing/storage-engine-latency-curves/), [parallel storage with IOR and mdtest](/writing/ior-mdtest-parallel-storage/) and [checkpoint publication and restart tails](/writing/compare-checkpoint-tails-under-mixed-load/).

Related engineering method: [Qualify Ceph CRUSH device-class placement against rack failure domains](/writing/ceph-crush-device-class-rack-placement-qualification/).
