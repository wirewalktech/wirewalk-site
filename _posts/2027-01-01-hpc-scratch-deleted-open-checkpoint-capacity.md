---
layout: post
title: "Find deleted-but-open checkpoint files consuming HPC scratch space"
seo_title: "Linux HPC Scratch: Diagnose Deleted-Open Files and df/du Mismatches"
description: "Distinguish deleted checkpoint names from live file references, verify inode and mount identity, and recover node-local capacity safely."
summary: "A small locally executed Linux fixture demonstrates the open-file lifetime that can keep checkpoint space allocated after directory cleanup."
date: "2027-01-01T18:32:45-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-scratch-deleted-open-checkpoint-capacity/
tags: [HPC, Linux, NVMe, Checkpoints, Slurm, Storage, Reliability]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, observability, reliability, schedulers]
---

An HPC node can have a clean-looking checkpoint directory and still have insufficient capacity for the next job. Consider a checkpoint writer holding its output file open while a cleanup process unlinks that pathname. A directory walk can no longer see the name, but the writer may continue using the same inode and the filesystem may still be accounting for its storage.

This is not a reason to immediately restart a node or truncate a process's file descriptor. It is a reason to distinguish namespace visibility from object lifetime and to confirm that the missing space is actually on the node-local volume being diagnosed.

The Linux behavior below is documented in [unlink(2)](https://manpages.debian.org/trixie/manpages-dev/unlink.2.en.html) and [/proc/pid/fd](https://manpages.debian.org/trixie/manpages/proc_pid_fd.5.en.html), from Linux man-pages 6.9.1. The bounded fixture was executed in a local Linux 6.18.64 ext4 workspace with Python 3.12.16. It illustrates semantics, not an NVMe performance benchmark or a claim about a production cluster.

## Start with a specific volume and job

Use the site-approved node-local scratch path for the affected allocation. Verify that the reported filesystem is the intended mount rather than a directory on the root device, an overlay or a remote filesystem. Capture the filesystem type, device identity, the job lifetime and observed free space before cleaning anything.

Read-only commands on an authorized node:

```bash
: "${SCRATCH:?Set the site-approved scratch root}"
findmnt -T "$SCRATCH" -o TARGET,SOURCE,FSTYPE,MAJ:MIN
df -B1 -- "$SCRATCH"
df -i -- "$SCRATCH"
```

A narrowly scoped directory walk is often sufficient to examine the currently named job files; avoid recursively scanning all users' directories on a busy volume. Within a small, owned job directory:

```bash
: "${JOBDIR:?Set the owned job directory}"
findmnt -T "$JOBDIR" -o TARGET,SOURCE,FSTYPE,MAJ:MIN
du -x -B1 -s -- "$JOBDIR"
```

These numbers are not directly interchangeable: `df` describes the filesystem's space accounting while `du` sums storage associated with names traversed in the directory tree. The latter command examines one job only; other jobs, reserved space, metadata, permissions, snapshots, shared extents and filesystem allocation rules can account for differences. An inode-limit failure also differs from a block-capacity failure. A mismatch is evidence to investigate, not sufficient evidence to terminate a process.

## Reproduce the lifetime with one small file

Save the following as `open-unlinked.py`; run it only within a disposable directory on a non-production Linux filesystem. The script creates a private directory inside the supplied root, writes just 1 MiB, closes the extra writer descriptor, then deletes the pathname while keeping the original descriptor open. No existing file is altered.

```python
import os, stat, sys, tempfile
with tempfile.TemporaryDirectory(dir=sys.argv[1]) as work:
    path = os.path.join(work, 'checkpoint.bin')
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
    try:
        with os.fdopen(os.dup(fd), 'wb') as f:
            f.write(b'A' * (1024 * 1024))
            f.flush()
            os.fsync(f.fileno())
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode)
        assert before.st_nlink == 1
        print(f'linked: links={before.st_nlink} apparent_bytes={before.st_size}')
        os.unlink(path)
        after = os.fstat(fd)
        assert after.st_nlink == 0 and after.st_ino == before.st_ino
        assert not os.path.exists(path)
        assert os.pread(fd, 16, 0) == b'A' * 16
        print(f'unlinked: links={after.st_nlink} apparent_bytes={after.st_size} '
              f'allocated_bytes={after.st_blocks * 512}')
        print(f'path_exists={os.path.exists(path)} data_read_ok=True '
              f'same_inode={after.st_ino == before.st_ino}')
        fd_path = f'/proc/self/fd/{fd}'
        assert os.stat(fd_path).st_ino == before.st_ino
        print('proc_fd_still_resolves=True')
    finally:
        os.close(fd)
    assert not os.path.lexists(fd_path)
    print('after_close: descriptor_gone=True')
```

The following transcript is the actual locally recorded fixture output. It contains no production device or host measurements.

```text
$ python3 --version
Python 3.12.16
$ uname -r
6.18.64
$ findmnt -T . -o FSTYPE -n
ext4
$ python3 open-unlinked.py .
linked: links=1 apparent_bytes=1048576
unlinked: links=0 apparent_bytes=1048576 allocated_bytes=1048576
path_exists=False data_read_ok=True same_inode=True
proc_fd_still_resolves=True
after_close: descriptor_gone=True
```

The link count went to zero without changing the inode held by the descriptor. The file data remained readable and allocated blocks were reported while that descriptor was open. After closure the descriptor no longer existed. The fixture does not assert that an exact whole-filesystem free-space delta occurred, nor that all snapshots or other filesystem consumers immediately free their underlying storage.

## Inspect a known job's file references

Obtain the PID from the job owner or the site's scheduler/process-accounting mechanism. Confirm that it belongs to the affected workload and that examination is authorized. In a multi-process job, restrict the first inspection to likely writer ranks and coordinate any wider investigation with the administrator. Do not assume that the batch-shell PID owns the application's output file.

The following bounded Python listing uses the process's existing descriptor entries, not the file contents. Run it only for an approved PID and path. It deduplicates reported regular files within that PID using device and inode; aggregate across PIDs by the same tuple instead of adding duplicates. Do not publish output showing private paths or job identifiers.

```bash
: "${PID:?Set the verified workload PID}"
python3 - "$SCRATCH" "$PID" <<'PY'
import os, stat, sys
device = os.stat(sys.argv[1]).st_dev
fdroot = f'/proc/{int(sys.argv[2])}/fd'
seen = set()
try:
    entries = list(os.scandir(fdroot))
except OSError as err:
    raise SystemExit(f'descriptor inventory unavailable: {err.errno}')
for entry in entries:
    try:
        data = os.stat(entry.path)
    except FileNotFoundError:
        continue  # descriptor may have been closed or process exited
    except OSError as err:
        print(f'fd={entry.name} unreadable_errno={err.errno}')
        continue
    if (data.st_dev != device or not stat.S_ISREG(data.st_mode)
            or data.st_nlink != 0):
        continue
    key = (data.st_dev, data.st_ino)
    if key in seen:
        continue
    seen.add(key)
    print(f'fd={entry.name} dev={data.st_dev} inode={data.st_ino} '
          f'logical={data.st_size} blocks512={data.st_blocks}')
PY
```

This scan is a point-in-time observation. File descriptors and their numbers can be reused while it runs. Access is subject to procfs and ptrace permission rules; if the process and observer use different mount/PID namespaces or the query is blocked, escalate through authorized administration. Do not weaken ptrace or procfs controls to make a diagnostic work. The method can miss files retained by mappings or other processes not inspected, and does not substitute for filesystem-specific tools. NFS and distributed filesystem deletion semantics can differ; consult the actual implementation before extending this local-filesystem interpretation.

An apparent file size is not a reliable estimate of allocated physical bytes for sparse, compressed or shared extents. Use reported allocated blocks as a local clue, not a promise of space reclaimable through a specific action.

## Restore capacity without destroying the checkpoint

If a writer still needs the file, coordinate an application-supported close, checkpoint rotation or controlled completion. An unlinked descriptor cannot be made durable merely by noticing it. Decide whether the application can finish and publish a validated new generation, or whether it should follow its documented restart workflow. Do not truncate through `/proc/PID/fd/N`, open it for writes, send arbitrary signals, or kill unrelated processes to reduce the counter.

After the agreed process lifecycle action, recheck the original filesystem's free space and the owned job's completion evidence. The capacity gate is sufficient free bytes and inodes on the actual intended volume, plus verified availability of the required scientific output or restart checkpoint. If another process or snapshot retains storage, diagnose that separately.

For prevention, assign the writer responsibility for closing old generations before the cleanup process regards them as expired. Require a completion manifest and a scheduler-side job-lifecycle check before cleaning job-owned scratch. On a disposable allocation, validate routine rotation, controlled cancellation and subsequent job admission. This is a better capacity contract than trusting an empty directory.

Primary references: [Linux man-pages 6.9.1 unlink(2)](https://manpages.debian.org/trixie/manpages-dev/unlink.2.en.html), [proc_pid_fd(5)](https://manpages.debian.org/trixie/manpages/proc_pid_fd.5.en.html). Checked January 1, 2027.

Read next: [Slurm node-local scratch staging and result publication](/writing/slurm-node-local-scratch-staging-result-publication/), [Storage Scale filesets, inodes and quotas](/writing/storage-scale-filesets-inodes-quota-troubleshooting/), [Distributed AI checkpoint storage and restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/).
