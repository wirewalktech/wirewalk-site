---
layout: post
title: "Qualify cgroup I/O limits for shared HPC checkpoint disks"
seo_title: "Linux cgroup v2 I/O Limits for HPC Checkpoint Isolation"
description: "Validate block-device attribution, writeback, I/O throttling and checkpoint tail latency before relying on cgroup v2 limits on shared HPC nodes."
summary: "A device-aware isolation test separates application write rates, cgroup accounting, writeback and checkpoint completion."
date: "2027-01-01T09:08:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/cgroup-io-controller-checkpoint-isolation/
tags: [HPC, Linux, cgroup v2, Checkpoints, Storage, QoS]
content_type: Technical guide
domain: Distributed storage
---

Two jobs sharing a local NVMe scratch device can see very different checkpoint completion times, even when their average throughput appears acceptable. The Linux I/O controller provides a mechanism for limiting block I/O by cgroup, but it acts on devices and depends on correct task and writeback attribution. Applying an I/O limit by pathname or assuming it is also a bound on parallel filesystem traffic can produce false isolation.

This Linux 6.12 documentation-based procedure concerns a test node's local block-device workload. It does not modify Slurm-owned cgroups, claim tested hardware performance, or extend a local limit to a remote storage service.

## Verify the accounting boundary

Run within a site-approved test allocation on an existing scratch directory. Locate the cgroup v2 mount and inspect the actual process's cgroup. For the commands below, point `CG` at the non-root cgroup that contains the checkpoint process. Derive it using the site's scheduler or container tooling, especially where mount and cgroup namespaces differ.

```bash
uname -r
findmnt -t cgroup2
cat /proc/self/cgroup
findmnt -T "$SCRATCH" -o TARGET,SOURCE,FSTYPE,MAJ:MIN
lsblk -o NAME,TYPE,MAJ:MIN,PKNAME,MOUNTPOINTS
cat "$CG/io.stat"
cat "$CG/io.max"
cat "$CG/io.pressure"
```

Keep the target filesystem, device hierarchy and major/minor number with each snapshot. A partition, logical volume, RAID or device-mapper stack can create several candidate device identities. Match the real accounting rows to the device performing the experiment, not the human-friendly mount name; do not blindly sum multiple layers of a stacked device.

The [Linux 6.12 cgroup v2 I/O controller documentation](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html#io) defines `io.stat`, limits in `io.max`, and pressure information. Controller availability and enabled descendants are configuration-dependent. Ask the delegated-cgroup owner for parent constraints and effective assignments. Missing entries are not evidence of zero I/O.

## Separate buffered writes from block I/O

The kernel may acknowledge a buffered write before dirty pages reach the device. The v6.12 controller documentation identifies filesystems with cgroup-aware writeback and describes the joint memory/I/O accounting mechanism. It also warns that page and inode ownership are tracked at different granularities, which matters for a file written by several groups.

Give each test workload its own files and directories on the selected filesystem. Record whether the application uses buffered or direct I/O, its explicit flush behavior, and what completion actually means for the application's restart procedure. Include a later observation window to capture asynchronous writeback. Avoid interpreting a low device-byte count in the first interval as unexpectedly high storage performance.

In shared network filesystems, locally visible device counters may fail to describe the remote data path. Do not apply this test as if it directly controlled Lustre OSS throughput, NFS server writes or object-storage PUTs.

## Build a two-workload isolation experiment

Use an isolated local scratch device with a defined capacity ceiling and disposable, non-sensitive checkpoint data. Establish the correctness and restart test first. Capture each workload alone at the same process count and CPU placement, then run them together under the unchanged default policy. In a separate authorized pilot, have the cgroup owner apply a documented I/O policy to a disposable delegated cgroup, not a running shared scheduler subtree.

For the policy phase, `io.max` exposes read/write bytes per second and operations per second keyed by major/minor device; brief bursts can occur. The policy owner must document the pre-existing per-device line and any limits imposed by ancestors. No cap value should be copied from another system without testing checkpoint deadlines.

Track application checkpoint completion and restore correctness, per-device read/write bytes and operations, elapsed time, cgroup I/O pressure, unused device capacity and latency distribution across repeated runs. Compute rates from matching start and end snapshots divided by elapsed time; discard windows with cgroup recreation, device changes or counter discontinuity. Compare isolated throughput, concurrent baseline and constrained concurrent case without treating cached application writes as completed physical I/O.

## Accept or roll back with evidence

Protect the foreground job's checkpoint deadline and minimum useful progress, while checking the capped job can still complete successfully. A configuration that merely defers writes until the timed interval is over fails the intended isolation test. Report any increase in memory pressure, queueing or sync time as a tradeoff. Set the acceptable checkpoint tail and restart criteria before testing.

At the end of the pilot, stop test workloads and have the cgroup owner restore the recorded original limit entries, verify effective parent policy is unchanged, and remove the disposable fixture only after all processes exit and checkpoint validation finishes. Do not send arbitrary writes to a production `io.max` file. If local accounting cannot establish the boundary, investigate job-specific storage placement or application scheduling rather than asserting that a local I/O policy guarantees remote service.

Related: [checkpoint tails under mixed load](/writing/compare-checkpoint-tails-under-mixed-load/) and [cgroup memory-pressure triage](/writing/linux-cgroup-memory-pressure-triage/).
