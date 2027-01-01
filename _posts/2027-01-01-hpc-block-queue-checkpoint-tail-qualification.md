---
layout: post
title: "Separate block queue backlog from HPC checkpoint completion time"
seo_title: "Linux Diskstats Queue Depth and HPC Checkpoint Latency Qualification"
description: "Calculate reset-aware block I/O deltas, queue occupancy and request latency while comparing checkpoint completion under matched local-storage load."
summary: "Distinguish a saturated local NVMe path from buffered completion or remote storage delays without turning a busy-time counter into a utilization verdict."
date: "2027-01-01T11:27:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/hpc-block-queue-checkpoint-tail-qualification/
tags: [HPC, Linux, NVMe, Checkpoints, Storage, Observability]
content_type: Technical guide
domain: HPC storage and recovery
---

A checkpoint wall-time regression accompanied by a high disk busy-time reading is a clue, not a complete explanation. It can reflect scheduler overlap, local block queue contention, writeback from an earlier phase or an application waiting for a remote destination. NVMe devices support multiple outstanding requests; a one-number utilization percentage cannot establish their throughput or latency ceiling.

This guide follows the [Linux 6.12 block I/O statistics reference](https://docs.kernel.org/6.12/admin-guide/iostats.html) and [sysfs block-stat definitions](https://docs.kernel.org/6.12/block/stat.html), checked January 1, 2027. The arithmetic fixture was executed locally using modeled counters. No physical disk performance or real checkpoint workload was measured.

## Define the measured layer before collecting any numbers

For a job staging output to host-local NVMe, identify the mount and the device stack. Do not silently substitute a namespace on another device or add counters from a logical volume and its underlying disks as though they represented independent work.

Within an owned scratch allocation, confirm the local mount and the relevant block name. These commands are read-only:

```bash
uname -r
findmnt -T "$SCRATCH" -o TARGET,SOURCE,FSTYPE,MAJ:MIN
lsblk -o NAME,KNAME,MAJ:MIN,TYPE,PKNAME,MOUNTPOINTS
cat "/sys/block/$DEV/dev"
cat "/sys/block/$DEV/stat"
cat /proc/sys/kernel/random/boot_id
```

DEV must be the approved block-level object; adjust the sysfs path for a partition if explicitly observing one. Read identity, availability and relevant topology at the start and end of each run. Device recreation or counter reset is possible even if a human-readable name remains unchanged. A local NVMe observation does not measure a network filesystem's server-side queue. For remote storage, collect agreed server or client RPC evidence at the relevant layer instead.

The Linux 6.12 interfaces expose completed reads and writes, corresponding sector counts and time accumulators, a current in-flight reading, device busy time and queue-weighted time. They also expose discard and flush fields on supporting devices. Flush counters are not tracked on partitions. The sector counters use 512-byte units regardless of the device's physical block size. Disregard samples crossing a reboot, hotplug or device identity change.

## Derive interval metrics with explicit units

Use monotonic time for sample spacing and UTC for evidence correlation. The first eleven values of the sysfs stat file are enough for the following calculation.

| Quantity | Expression for interval |
|---|---|
| Completed write IOPS | change in write completions / elapsed seconds |
| Completed write MiB/s | change in written sectors × 512 / elapsed seconds / 2^20 |
| Aggregate mean write request time | change in write milliseconds / change in completed writes |
| Approximate mean outstanding I/O | change in weighted I/O milliseconds / elapsed milliseconds |
| In-flight requests | last instantaneous gauge, not a cumulative change |

Request-time averages span the kernel block request lifecycle, not the application's write call. Requests that cross a sample boundary may skew short windows; deliberate longer steady phases and separate drain windows make the metrics more interpretable. Since Linux 5.0, device busy-time accounting can miss some intervals during concurrent long requests. Never claim a measured saturation percentage merely from that field. A mean hides tail behavior even when its unit is correct.

Use this local fixture to check the interval math before installing a collector. The before/after values are invented deterministic data, not a disk observation.

```python
def interval(before, after, elapsed_s):
    if elapsed_s <= 0 or len(before) < 11 or len(after) < 11:
        raise ValueError("invalid sample")
    d = [y-x for x, y in zip(before[:11], after[:11])]
    # Field 9 (index 8) is a gauge, so decreases there are legitimate.
    if any(d[i] < 0 for i in range(11) if i != 8):
        raise ValueError("reset or changed device")
    return (
        d[4] / elapsed_s,
        d[6] * 512 / elapsed_s / 2**20,
        d[7] / d[4] if d[4] else None,
        d[10] / (elapsed_s * 1000),
        after[8],
    )

before = [10,0,80,25,100,0,1000,500,3,200,800]
after = [10,0,80,25,300,0,3048,1700,1,1000,4800]
assert interval(before, after, 2) == (100, 0.5, 6, 2, 1)
try:
    interval(before, [0]*11, 2)
except ValueError:
    pass
else:
    raise AssertionError("reset accepted")
idle = interval(before, before, 2)
assert idle[2] is None
print("write IOPS=100; MiB/s=0.5; mean ms=6; mean outstanding=2; in-flight=1")
print("reset rejected; zero-completion latency undefined")
```

Executed locally on January 1, 2027:

```text
write IOPS=100; MiB/s=0.5; mean ms=6; mean outstanding=2; in-flight=1
reset rejected; zero-completion latency undefined
```

This fixture only performs the math. A real collector must also compare boot ID, major/minor, serial or namespace identity where readable, and record each sample's device-layer selection. Missing or malformed intervals should appear as missing, not zero load.

## Collect the checkpoint and the queue together

Choose a representative checkpoint format and safe owned test files. Lock the checkpoint size, process count, restart validation, local staging destination, filesystem options and required sync behavior. Use a fresh staging directory and budget capacity for all trials; never use a raw NVMe device as a benchmark target.

Capture sequential measurements in at least four phases:

- **Warm baseline:** one workload writes and syncs its checkpoint, then performs a verified read-back or restart.
- **Compute overlap:** the same workload writes while approved representative CPU/GPU compute runs, but no additional I/O workload is introduced.
- **I/O coexistence:** repeat under a controlled, bounded competing I/O pattern representing actual stage-in/out operations. Write to separate test files; preserve both jobs' completion records.
- **Drain:** continue collecting device counters after application-level completion until the chosen durability boundary and background writeback observation are complete.

Repeat matched trials in alternating order. Keep command-duration, application checkpoint start and stop, elapsed sync or close stage, restart result, and block-layer metrics on a common timeline. Measure application-level checkpoint tail separately, not from the request mean. Use the same trial count and percentile method for both conditions. If the application treats remote replicated storage as the recovery target, a local sync does not establish replicated durability; validate that target independently.

## Make a capacity decision from observed relationships

| Observation | Interpretation to test |
|---|---|
| Longer checkpoint tails, higher weighted queue and higher mean request duration | Local contention is plausible; separate overlapping I/O, test queue-producing workloads and retest matched runs. |
| High busy time without queue growth or checkpoint regression | Device is active; no evidence alone that admission should be reduced. |
| Write request counts rise mainly after application reports success | Application may acknowledge buffered writes before later device work; inspect explicit sync, restart and destination semantics. |
| Longer checkpoint tail with unchanged local block metrics | Investigate application serialization, metadata, remote I/O, scheduler delay or CPU contention. |
| Collector counter resets or path identity changes | Invalid paired interval; do not compare it to baseline. |

If acceptance fails, prefer a narrower staging concurrency limit, checkpoint timing separation or a different approved storage tier followed by retest. Hardware purchases require workload-correct tail and recovery improvement under an equivalent service target, not a derived percent-busy threshold. Any queue-depth or controller policy change belongs to the node/storage owner in a maintenance window; record and restore the prior setting if results regress. The procedure itself does not require a device tuning change.

Related commissioning methods include [cgroup I/O isolation](/writing/cgroup-io-controller-checkpoint-isolation/), [fio verification and sync boundaries](/writing/fio-file-verification-sync-boundary/) and [distributed AI checkpoint restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/). Their evidence is complementary: an isolated local device queue is not a verified distributed restart.
