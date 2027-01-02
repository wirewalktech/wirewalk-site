---
layout: post
title: "Test CephFS metadata failover by rank, not MDS count"
seo_title: "CephFS MDS Failover Acceptance: Standby Replay and Rank Coverage"
description: "An acceptance plan for CephFS metadata rank failover, standby replay placement, client recovery and namespace correctness."
summary: "Validate CephFS recovery per active metadata rank with a controlled metadata workload and an explicit takeover coverage map."
date: "2027-01-01T09:23:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/cephfs-mds-standby-replay-failover-acceptance/
tags: [HPC, CephFS, Ceph, Parallel storage, Reliability, Acceptance testing]
content_type: Technical guide
domain: Storage and data
---

When thousands of scientific jobs create checkpoint directories, stage source trees or traverse training data, namespace availability can be as important as the data pool's throughput. A cluster with the intended number of metadata-server daemons may nevertheless have a different recovery exposure for each active CephFS metadata rank.

**Scope and evidence:** Ceph Tentacle (20.x) official documentation. This is a proposed acceptance procedure, not an executed Ceph cluster test. Exact installed version, topology, client versions and storage health belong in the test record.

## Define takeover coverage

CephFS standby-replay follows the journal of a particular active MDS. The Tentacle documentation notes that each active rank can have one standby-replay and that a replay standby is not available to replace another rank. A regular standby has a different availability role; a cluster-wide count obscures which candidate can replace which rank. Multiple filesystems can also make a common standby count misleading.

Build an inventory by filesystem and rank. Include active daemon identity, replay candidate, generic eligible spare, host failure domain, relevant data and metadata pool health, and availability of that rank's replacement if another failure has already occurred. Check placement on separate failure domains; two daemons on one host are not evidence of host-failure redundancy.

## Read-only preflight

The following Ceph CLI queries are for an authorized cluster administrator. Review the contents locally because host identities and pool names can be sensitive. Do not trigger a failure from these commands.

```bash
ceph versions
ceph -s
ceph health detail
ceph fs dump
ceph fs status "$FS"
ceph fs get "$FS"
```

Review the per-rank active and standby states alongside the complete filesystem map. The documentation distinguishes states such as standby, standby-replay, replay and active. Record existing warning conditions, including insufficient standby or a degraded filesystem. An unresolved failed rank, unhealthy metadata pool, lack of monitor quorum or unexpected recovery activity is a stop condition.

## Prepare a representative client canary

In a standalone lab filesystem or approved acceptance cluster, create a unique scratch directory. Use at least two clients with the mount stack and version intended for production. Client A writes an agreed small test record containing a sequence number and deterministic digest to a temporary file, flushes it and renames it to the final name. Where the client supports it, sync the directory before recording an acknowledged operation. Client B repeatedly opens final names and validates sequence/digest and the intended rename visibility. Keep the acknowledgment ledger outside the tested filesystem. A concurrently running reader checks that pre-existing, unchanged files remain readable and verifies their digests. Record whether a client operation was acknowledged or still in progress at the moment of interruption.

Test a representative metadata operation rate without saturating the lab. Measure operation latency continuously and preserve both client and server clocks; measure longest successful-operation gap using a single client's monotonic clock so wall-clock changes do not masquerade as downtime.

## Trigger one controlled failover

Run this stage only on an isolated authorized cluster with a healthy fallback path and a documented rollback procedure. Never trigger the following operation on a production filesystem as a routine test. Select a particular active rank and record the target daemon identity before the change.

The Tentacle administration guide documents `ceph mds fail <gid/name/role>`, which marks an MDS failed and may initiate failover. The original daemon can restart; it is important to trace actual daemon and rank identity, not assume a host is now unavailable. Use the approved form for your lab with the exact target confirmed by both operators. Do not repeatedly fail daemons to force a particular transition.

Observe the filesystem map, replay progress, client operation stalls and the return to an active rank. Repeat only after the filesystem and standby coverage are restored. Test a generic standby and a replay standby in separate planned configurations if both are part of your decision. A planned daemon failure does not prove host, network or metadata-pool failure behavior; those need distinct isolation tests.

## Accept by data and service behavior

Agree on thresholds before execution: maximum acknowledged-operation loss (normally zero for the agreed durability contract), maximum namespace outage, acceptable recovery latency and time to restore standby coverage. Verify every acknowledged renamed file and every pre-existing reference digest. Record unacknowledged operations separately; their presence or absence is not the same as loss of acknowledged work. Verify old client mounts and a fresh client. New mounts recovering while existing jobs remain blocked is not a pass.

Fail the test if a rank remains unavailable, an acknowledged record is missing or changed, or the expected replay coverage is not restored. After completion, restore any pre-approved test configuration to its recorded baseline, wait for stable active ranks and standby coverage, and only then clean up the uniquely named scratch directory. Escalate an unrecovered rank to the storage owner rather than improvising repair commands.

## Primary references

- [Ceph Tentacle: standby daemons and standby replay](https://docs.ceph.com/en/tentacle/cephfs/standby/).
- [Ceph Tentacle: MDS states](https://docs.ceph.com/en/tentacle/cephfs/mds-states/).
- [Ceph Tentacle: filesystem administration](https://docs.ceph.com/en/tentacle/cephfs/administration/).
- [Ceph Tentacle: CephFS health messages](https://docs.ceph.com/en/tentacle/cephfs/health-messages/).
- Compare with [Lustre metadata operations](/writing/lustre-metadata-capacity-performance-operations/) and [distributed AI checkpoint restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/).

Related engineering method: [Qualify Ceph RBD exclusive-lock takeover before restarting an HPC volume writer](/writing/ceph-rbd-exclusive-lock-takeover-fence-qualification/).
