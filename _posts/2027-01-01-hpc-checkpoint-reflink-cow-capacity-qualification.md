---
layout: post
title: "Budget copy-on-write headroom before using reflinks for HPC checkpoints"
seo_title: "HPC Checkpoint Reflinks: Test Copy-on-Write Isolation and Capacity"
description: "Qualify Linux reflink support, distinguish explicit cloning from ordinary copies, and model write-stage capacity before enabling checkpoint clones."
summary: "A bounded local filesystem test separates reflink rejection from a valid ordinary copy, and a capacity model exposes the cost deferred to later writes."
date: "2027-01-01T18:32:45-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-reflink-cow-capacity-qualification/
tags: [HPC, Checkpoints, Linux, Storage, Reflink, NVMe, Capacity]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, reliability, benchmarking, economics]
---

A checkpoint copied into a new working file through a supported reflink can initially share storage with its source. That is attractive for restart experiments and ensemble workloads. But the workflow may defer substantial allocation until its first writes, and a clone is only useful if the installed filesystem really supports the intended operation.

The procurement question is not whether a clone command appeared fast. It is whether the destination is an independent logical file, remains scientifically valid, and can sustain the expected rewrite pattern when many jobs allocate new blocks concurrently.

The source baseline is [Linux man-pages 6.03 FICLONE/FICLONERANGE](https://manpages.debian.org/bookworm/manpages-dev/ioctl_ficlonerange.2.en.html) and [GNU coreutils 9.1 cp](https://manpages.debian.org/bookworm/coreutils/cp.1.en.html). A small bounded fixture was executed on a local Linux 6.18.64 ext4 workspace using GNU coreutils 9.7 and Python 3.12.16. The explicit clone was rejected there; the ordinary-copy control succeeded. No reflink-capable production storage, real checkpoint, throughput, latency or restart performance has been measured.

## Understand the boundary of sharing

The Linux FICLONE interface, when supported, can make two files share underlying storage while allowing independent changes to a destination. The source and destination need to be on the same mounted filesystem. FICLONERANGE supports ranges, subject to implementation-specific alignment and other constraints.

A reflink is not a hard link. Hard links identify the same inode; writing via either name changes the same file. A successful reflink provides a separate file with sharing that the implementation manages through copy-on-write. It is also not an independent disaster-recovery copy: removing or losing the underlying filesystem can remove both logical files.

An atomic file-clone operation is not an atomic snapshot across a multi-file checkpoint, and it is not automatically a durable publication boundary. The framework must still establish checkpoint completeness and consistency across ranks and files, and validate later restarts. Clone an application-complete generation or a documented consistent snapshot, not an arbitrary collection of files being modified by active tasks.

## Force the distinction during acceptance

GNU cp's documented options give an acceptance test explicit semantics:

| Command mode | Acceptance interpretation |
| --- | --- |
| `--reflink=always` | Request a clone and fail if it cannot be performed. |
| `--reflink=auto` | Permit cloning but allow a conventional copy if cloning is unavailable. |
| `--reflink=never` | Request a conventional copy rather than a reflink. |

A successful automatic copy must not be counted as proof of cloning. Default behavior can also vary between tool versions; record the exact mode and build. Copy speed, apparent file sizes and matching file hashes alone cannot distinguish the physical implementation.

Before a trial, confirm the target mount and its documented support, project quota policy, expected cache behavior and source/destination ownership. Use a restricted, disposable scratch fixture, not a real checkpoint directory or an active allocation.

```bash
: "${TESTROOT:?Set a disposable approved local test directory}"
findmnt -T "$TESTROOT" -o TARGET,SOURCE,FSTYPE,MAJ:MIN
df -B1 -- "$TESTROOT"
df -i -- "$TESTROOT"
cp --version | head -1
```

Even two paths on the same host may reside on separate mounts; an explicit clone is expected to fail on incompatible paths or an unsupported filesystem. Avoid copying the error artifact into the next stage as if it were a complete generation.

## Run the isolation fixture

Save this as `reflink-check.py`. It creates a private working directory, writes a 1 MiB source, and tests an explicit clone and ordinary-copy control. It verifies byte agreement, separate inode numbers on successful copies, and isolation when the first 4096 bytes of each destination are modified. Python 3.11 or newer is required for `hashlib.file_digest`; the fixture uses GNU cp.

```python
import hashlib, os, subprocess, sys, tempfile

def digest(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

with tempfile.TemporaryDirectory(dir=sys.argv[1]) as work:
    source = os.path.join(work, 'source.bin')
    with open(source, 'xb') as f:
        f.write(b'A' * (1024 * 1024))
        f.flush()
        os.fsync(f.fileno())
    source_hash = digest(source)
    for mode in ('always', 'never'):
        dest = os.path.join(work, mode + '.bin')
        result = subprocess.run(
            ['cp', '--reflink=' + mode, '--', source, dest],
            capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C'})
        print(f'mode={mode} copy_exit={result.returncode}')
        if result.returncode:
            if 'Operation not supported' in result.stderr:
                print('reason=Operation not supported')
            else:
                print(result.stderr.strip().replace(work, '<fixture>'))
            assert mode != 'never'
            continue
        assert digest(dest) == source_hash
        assert os.stat(source).st_ino != os.stat(dest).st_ino
        with open(dest, 'r+b') as f:
            f.write(b'B' * 4096)
            f.flush()
            os.fsync(f.fileno())
        assert digest(source) == source_hash
        assert digest(dest) != source_hash
        print('initial_hash_equal=True distinct_inodes=True '
              'source_unchanged=True destination_changed=True')
```

Actual execution in the local ext4 workspace:

```text
$ cp --version | head -1
cp (GNU coreutils) 9.7
$ python3 --version
Python 3.12.16
$ uname -r
6.18.64
$ findmnt -T . -o FSTYPE -n
ext4
$ python3 reflink-check.py .
mode=always copy_exit=1
reason=Operation not supported
mode=never copy_exit=0
initial_hash_equal=True distinct_inodes=True source_unchanged=True destination_changed=True
```

The ordinary-copy control passed the isolation check, but acceptance of clone acceleration would be blocked on this mount. The script continues intentionally after explicit-clone failure so that a supported ordinary-copy path can be tested. That does not mean the mount passed clone qualification. On a capable filesystem, a zero exit and passing isolation checks establish the API-level behavior of this small request; they are not proof of the application's multi-file restart correctness, measured sharing across an entire dataset, or sustainable performance.

## Estimate the deferred allocation

Consider a modeled 100 GiB dense checkpoint retained as an immutable baseline. Four jobs create logical clones and each then overwrites distinct extents totaling 30 GiB in its own logical copy. In a simplified model with no compression, deduplication, allocation amplification or additional generations, the following amounts are useful planning scenarios:

| Stage | Modeled additional data allocation |
| --- | ---: |
| Four exact shared clones before modifications | Near zero for shared data blocks; metadata excluded |
| Four jobs each replace 30 GiB | 120 GiB |
| Four jobs eventually replace all 100 GiB | 400 GiB |

The 100 GiB source remains part of the occupied budget in every case. The figures are illustrative arithmetic, not measured file allocation. An overlapping logical range written in different destination clones can still require independent storage for each modified clone. A repeated write to a region that is already private may have different allocation behavior. Include metadata, allocation granularity, in-flight writeback/staging, output beyond the original size, older generations, replicas and operating reserve. Quotas may account for shared blocks differently from the physical free-space calculation.

The relevant demand is the peak simultaneous allocation during the rewrite and generation-retention window, not only the source size at clone creation. If a workflow cannot reserve enough capacity for a safe conventional copy or for the rewrite worst case, the policy requires a tested bound on the actual workload or rejection of the optimization.

## Qualify the target workload in staging

After the minimal clone fixture succeeds on an authorized test mount, run the application-specific checkpoint restart with a deterministic small workload. Hold software versions, source generation, layout, input parameters and node count constant. Compare the conventional-copy baseline and explicit-clone path separately. Gather the same fields for both:

- Copy start/end, error status, and log of the exact mode and installed filesystem/tool versions.
- Time to first verified resumed progress and final wall time, including the first checkpoint rewrite.
- Filesystem free-space and project quota observations at controlled intervals on an otherwise isolated volume, plus additional data/metadata allocation where supported.
- Application restart checks: complete input manifest, independent output hash or documented scientific tolerance and a verified new checkpoint generation.
- Parallel admission at the intended number of concurrent clones, within a bounded staging budget; abort before the approved capacity floor.

Use filesystem-native extent/refcount reporting only as documented for the installed release; per-file apparent or allocated size cannot simply be summed as physical space on a shared-extent filesystem. Watch for late allocation failures and retain a known valid source. Do not manufacture ENOSPC by filling a shared or production volume.

Rollback is not deleting the last durable generation. Stop new clone admission, leave the immutable source intact, close the test handles, and remove only confirmed disposable destinations. Return to the independently verified ordinary-copy workflow when adequate space is reserved. Re-read the storage and restart validation after cleanup.

Adopt the optimization only when the explicit clone succeeds on the target configuration, the independent-copy and application correctness controls pass, and the deferred allocation remains within the tested capacity envelope. A fallback may still be acceptable, but it is a different capacity and performance contract and should be reported as such.

Primary references: [Linux man-pages 6.03 FICLONE/FICLONERANGE](https://manpages.debian.org/bookworm/manpages-dev/ioctl_ficlonerange.2.en.html), [GNU coreutils 9.1 cp](https://manpages.debian.org/bookworm/coreutils/cp.1.en.html). Checked January 1, 2027.

Read next: [Slurm node-local scratch staging and result publication](/writing/slurm-node-local-scratch-staging-result-publication/), [Distributed AI checkpoint storage and restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/), [Compare checkpoint tails under mixed load](/writing/compare-checkpoint-tails-under-mixed-load/).

Related engineering method: [Qualify sparse HPC checkpoint migration by logical integrity and allocation](/writing/hpc-sparse-checkpoint-copy-capacity-acceptance/).

Related engineering method: [Reject shared-inode checkpoint generations before HPC restart](/writing/hpc-checkpoint-hardlink-alias-qualification/).
