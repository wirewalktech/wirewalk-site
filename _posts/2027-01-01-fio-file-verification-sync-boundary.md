---
layout: post
title: "Use fio to separate checkpoint write completion from verified readback"
seo_title: "fio HPC Storage Testing: Write Completion, Sync and Readback Verification"
description: "Design a bounded regular-file fio test for checkpoint I/O, record sync semantics and verify data independently of reported bandwidth."
summary: "Measure the correct write boundary, verify the data and distinguish a storage integrity test from an application restart acceptance test."
date: "2027-01-01T08:05:00-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/fio-file-verification-sync-boundary/
tags: [Storage, fio, Checkpoints, Performance, Acceptance Testing]
content_type: Benchmark methodology
domain: HPC storage and recovery
---

A checkpoint writer can fill a client cache and report attractive throughput while the application is still waiting for data to become durable. A storage acceptance test should distinguish submission, I/O completion, synchronization and a subsequent validated read. These are four observations, not four names for seconds per checkpoint. The small procedure below uses fio's documented verification options and regular files in staging. It has **not** been executed in a storage lab; pin the installed fio version and validate support before the run.

## Match the checkpoint shape

Begin with one compute client, one bounded new file, the intended storage mount and a documented acknowledgement contract. Record the real checkpoint's extent sizes, per-rank file ownership, count of simultaneous writers, open and close frequencies and synchronization behavior. A single-thread sequential workload provides a narrow baseline, not evidence that a thousand ranks will meet the deadline.

The [official fio manual](https://fio.readthedocs.io/en/latest/fio_doc.html) distinguishes buffered and direct I/O, end-of-write synchronization, integrity verification and I/O engine behavior. Under `direct=1`, fio requests nonbuffered I/O where supported, but that is not a proof that server memory or storage-device caches are absent. Similarly, a successful file synchronization is evidence about the filesystem's documented contract, not an independent power-loss test.

## Run a bounded regular-file test

Use a dedicated directory on a **disposable, quota-limited staging mount**. Run as an unprivileged test user. The commands create a unique temporary subdirectory inside an existing approved directory; they never open raw devices. Check free space, the mount's direct-I/O support with this client, and the workload owner and scheduler reservation. Ensure the executable is the Flexible I/O tester, not an unrelated program named fio.

```bash
# Set STAGING_DIR to the authorized existing test directory first.
set -eu
: "${STAGING_DIR:?Set the approved staging directory}"
test -d "$STAGING_DIR"
fio --version
df -h "$STAGING_DIR"
work=$(mktemp -d "$STAGING_DIR/fio-accept.XXXXXXXX")
printf 'evidence directory: %s\n' "$work"

fio --name=checkpoint --filename="$work/checkpoint.bin" \
  --ioengine=psync --rw=write --bs=1m --size=256m \
  --numjobs=1 --iodepth=1 --direct=1 --verify=crc32c \
  --do_verify=1 --verify_fatal=1 --end_fsync=1 \
  --output-format=json --output="$work/result.json"
```

The size is a deliberately small bound for a qualification fixture, not a representative production checkpoint. Use the same request parameters for the matched comparison, and retain the output directory for review. If the filesystem rejects nonbuffered I/O, stop; a buffered run can be another explicit experiment, not a silent replacement.

The fio documentation explains that the integrity pass checks a block header and data checksum. The verification phase follows writes; do not combine read and write bytes and call the aggregate write throughput. Capture elapsed process time separately if the objective includes the complete write-plus-verification lifecycle. A process exit code alone cannot show that the reported amount of work was correct. Parse the JSON and retain write and read accounting, any job-level error, latencies and the elapsed time from an independent monotonic timer around the operation.

## Test again without rewriting the file

The documented `verify_only` option checks contents left by an earlier write workload rather than issuing its writes. With the same fixed-volume workload and the original file intact, add `--verify_only=1` and choose a distinct output pathname. Do not add time-based mode; the reference documents that combination as unsupported. The reported write statistics of that later run are not physical writes, so exclude them from any write-performance comparison. A second client reading the data under a supported mount and application-level identity check can reveal a different class of problem, but do not claim that this fio verification itself constitutes a restart.

Record explicit comparability controls:

| Variable | Hold fixed or report |
| --- | --- |
| File identity | Test run ID, path, size and expected content |
| Software | fio version, filesystem client, server and kernel releases |
| Resource path | Node placement, mount, network and storage targets |
| Work shape | I/O engine, request size, writer count and degree of outstanding I/O |
| Service boundary | Sync policy, cache procedure and verification phase |

Change one variable at a time. For the real acceptance run, choose file counts and write sizes from observed scientific jobs, not from these fixture parameters. Repeat matched tests at agreed concurrency, including a separate bounded mixed-load test. Avoid forcibly dropping global caches, modifying storage assurance settings or running on a shared production volume.

## Stop, retain or retire

Fail the candidate if it reports an unexpected size, I/O error, integrity error, timeout or a missed application service objective. Keep raw reports even if the run fails. Use the original supported client configuration as the rollback path; no production settings need change for this fixture. Remove only the disposable directory through the staging owner's approved cleanup after retaining reports. A verified regular file is useful evidence, but checkpoint acceptance still requires that the actual application reads the intended generation and resumes with valid state.

Related: [IOR and mdtest](/writing/ior-mdtest-parallel-storage/), [checkpoint restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/), and [matched checkpoint tails](/writing/compare-checkpoint-tails-under-mixed-load/).

Related engineering method: [Qualify direct-I/O alignment on HPC checkpoint files before benchmarking](/writing/hpc-direct-io-alignment-admission/).

Related engineering method: [Qualify shared and private mapped writes before accepting checkpoint shards](/writing/hpc-checkpoint-mapped-writeback-qualification/).
