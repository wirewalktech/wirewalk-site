---
layout: post
title: "Qualify sparse HPC checkpoint migration by logical integrity and allocation"
seo_title: "HPC Sparse Checkpoint Migration: Verify Holes, Bytes and Capacity"
description: "Test logical integrity and allocation when copying sparse HPC data across tiers, and size migrations for the possible expansion of holes."
summary: "A bounded ext4 fixture demonstrates identical logical files with different allocations, then verifies a deliberate byte corruption to separate capacity savings from scientific integrity."
date: "2027-01-01T19:31:30-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-sparse-checkpoint-copy-capacity-acceptance/
tags: [HPC, Storage, Checkpoints, Linux, Sparse Files, Data Migration, Capacity]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, reliability, benchmarking, economics]
---

A simulation output, preallocated working file, or intermediate dataset may have a very large logical address space while occupying only a small quantity of allocated filesystem blocks. Copying the same byte sequence through another application, archive mechanism, or storage tier can fill the previously unallocated regions with explicit zero blocks. Neither a successful copy nor a matching checksum is evidence that this allocation advantage survived the migration.

This matters on a shared HPC system because users often budget the next campaign using current quota consumption and total free capacity. A transfer that makes a logically identical file denser may consume the temporary and target headroom before the application even begins its next run. Conversely, the lack of a sparse optimization is not necessarily a correctness problem if the storage has capacity and the destination preserves the data.

The behavior discussed here follows Linux man-pages 6.03 [lseek(2)](https://manpages.debian.org/bookworm/manpages-dev/lseek.2.en.html), [stat(2)](https://manpages.debian.org/bookworm/manpages-dev/stat.2.en.html) and [GNU coreutils 9.1 cp](https://manpages.debian.org/bookworm/coreutils/cp.1.en.html) as packaged by Debian bookworm. The small fixture was actually run using Python 3.12.16 and GNU coreutils 9.7 on local ext4. No production storage, real research checkpoint, migration speed, or quota enforcement was measured.

## Separate the three independent observations

A file has a logical length, a logical byte sequence, and a storage allocation. On Linux, the exposed st_size is its file length in bytes while st_blocks is its filesystem-reported allocation in 512-byte units. For sparse regular files these can differ substantially. They are not the same number as a storage administrator's backend physical allocation: compression, replication, erasure coding, snapshots, reserved pools, delayed allocation and quota-specific accounting can all have different boundaries. Use the actual target filesystem's quota and allocation semantics before making capacity commitments.

When data has not been written in a region, reading the corresponding sparse hole ordinarily yields zeros. This does not mean every zero region is a hole; a fully allocated extent can contain zeros as well. Linux SEEK_DATA and SEEK_HOLE provide a mapping interface useful for sparse-preserving readers and backup tools, but filesystems are permitted to report less precise information. A returned data region need not prove actual blocks were allocated; a trivial supported implementation can report the whole file as data and EOF as a hole. Filesystems may also reject the interface.

Before selecting a transport, ask which property the destination must preserve:

- Logical integrity: complete intended bytes, ordered correctly, with the expected length and an application-level restart check.
- Allocation policy: acceptable allocated bytes and quota change at the destination, after any documented synchronization and accounting delay.
- Retained sparse layout: necessary only if a sparse-aware downstream tool needs similar hole semantics. Do not require byte-for-byte extent metadata across unlike filesystems unless the format specifies that dependency.

## Reproduce the distinction on a small private test

The following test writes only two 4 KiB regions into a logical 8 MiB file. It makes independent copies using coreutils, disables reflink cloning to avoid confounding the comparison, uses explicit sparse policies, compares hashes across the entire logical byte sequence, and reports extent observations. Its final mutation is a negative control confined to the temporary test directory. Run in a disposable, quota-limited staging directory under a regular user account. The temporary directory and every file inside are unique to this test.

Use Python 3.11 or newer for hashlib.file_digest. Save as sparse-fixture.py.

```python
import errno, hashlib, os, pathlib, subprocess, tempfile

def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def data_ranges(path):
    fd = os.open(path, os.O_RDONLY)
    size = os.fstat(fd).st_size
    ranges = []
    try:
        pos = 0
        while pos < size:
            try:
                start = os.lseek(fd, pos, os.SEEK_DATA)
            except OSError as e:
                if e.errno == errno.ENXIO:
                    break
                if e.errno in (errno.EINVAL, errno.ENOTSUP):
                    return None
                raise
            end = min(size, os.lseek(fd, start, os.SEEK_HOLE))
            if not pos <= start < end <= size:
                raise RuntimeError("invalid extent report")
            ranges.append((start, end))
            pos = end
        return ranges
    finally:
        os.close(fd)

with tempfile.TemporaryDirectory(prefix="sparse-test-", dir=".") as d:
    p = pathlib.Path(d)
    src = p / "source"
    with src.open("xb") as f:
        f.write(b"A" * 4096)
        f.seek(4 * 1024 * 1024)
        f.write(b"B" * 4096)
        f.truncate(8 * 1024 * 1024)
        f.flush()
        os.fsync(f.fileno())
    for mode in ("never", "always"):
        subprocess.run(["cp", "--reflink=never", f"--sparse={mode}",
                        str(src), str(p / mode)], check=True)
    ref = digest(src)
    for path in (src, p / "never", p / "always"):
        st = path.stat()
        same = digest(path) == ref
        print(f"{path.name}: size={st.st_size} allocated={st.st_blocks * 512} "
              f"same_hash={same} data_ranges={data_ranges(path)}")
        assert st.st_size == 8 * 1024 * 1024 and same
    # Negative control: a byte changes without changing length.
    with (p / "always").open("r+b") as f:
        f.seek(0)
        f.write(b"Z")
    print("changed-byte negative control rejected:", digest(p / "always") != ref)
    assert digest(p / "always") != ref
```

```bash
python --version
cp --version | head -1
findmnt -T . -o FSTYPE -n
python sparse-fixture.py
```

The actual local run on January 1, 2027 returned:

```console
Python 3.12.16
cp (GNU coreutils) 9.7
ext4
source: size=8388608 allocated=8192 same_hash=True data_ranges=[(0, 4096), (4194304, 4198400)]
never: size=8388608 allocated=8388608 same_hash=True data_ranges=[(0, 8388608)]
always: size=8388608 allocated=8192 same_hash=True data_ranges=[(0, 4096), (4194304, 4198400)]
changed-byte negative control rejected: True
```

The three files initially had the same bytes and length, but the non-sparse destination consumed 8 MiB instead of 8 KiB of reported allocation, a 1024-fold difference on this tiny constructed input. That ratio is not a workload compression or storage benchmark. It exists because the deliberately sparse fixture contains just two populated blocks. Real checkpoint formats often write nearly all data; other filesystems may use a different allocation granularity or zero handling. In this test, changing an allocated first byte caused the expected checksum failure, even though the destination retained its logical length.

In a backend test, do not assume that --sparse=always promises the same physical layout or that a zero pattern proves use of a real sparse transport. Compare observed destination allocation and quotas after the actual transport runs. A cp fixture is a local semantic control, not a certification of an unrelated archive tool or parallel copier.

## Size temporary capacity for migration

In the conservative case, plan for logical bytes rather than allocated source bytes where a transport has not been qualified. Suppose a synthetic campaign has 100 sparse files of 80 GiB logical size but 5 GiB of source allocation each. The migration might preserve approximately 500 GiB of allocation or materialize up to 8,000 GiB of logical data before backend-specific accounting. If a target holds an old committed generation while an incoming generation is validated, include both allocations, staging copies, movement overhead and required reserve. Do not count the old generation as free until the retention policy and owner allow its deletion.

| Stage | Capacity question | Evidence |
| --- | --- | --- |
| Source generation | Is the apparent occupancy from reported blocks, filesystem quota, backend physical capacity, or logical size? | Capture all relevant metrics and their units. |
| Transport | Does the actual client preserve sparse regions or only the bytes? | Repeat on a known sparse pattern resembling the workload and a non-sparse control. |
| Target staging | Can the full logical-size worst case fit while earlier versions remain protected? | Approved capacity model and target-side quota, before transfer. |
| Verification and cutover | Can the application consume the complete copied generation? | Size, full integrity verification appropriate to the workflow, and actual restart/output checks. |

Use a representative file containing isolated extents, consecutive written zeros, partial extents, a trailing hole, and small dense metadata. Include a dense file to ensure the test does not infer implausible savings when none exist. Measure the destination after the filesystem settles according to its own allocation behavior. When source or destination quotas apply to logical rather than physical occupancy, account for that using actual quota records; the stat report is insufficient.

When deriving migration throughput, publish logical bytes completed and actual transfer/storage bytes only if independently observed. They answer different questions and can vary because of sparse handling, compression, and replication. Never use the logical byte total as a claim about fabric traffic.

## Promote only after the verification boundary

Stage in an isolated destination namespace. Keep the source checkpoint immutable during transfer and verify its generation identity. Compare the declared complete file set and content hashes, then perform the application's supported restart or readback in an approved allocation. Reject a destination with correct hashes but insufficient target quota or allocation headroom if the next campaign depends on that headroom. Equally, reject space-efficient files with incorrect bytes.

For a failed migration, retain the previous committed generation and diagnostics, remove only the explicitly disposable target copy through the documented cleanup procedure, and return to the earlier supported transfer configuration. A different transport option, filesystem feature, or client version should trigger repeat qualification before capacity is promised.

Primary references: [lseek(2)](https://manpages.debian.org/bookworm/manpages-dev/lseek.2.en.html), [stat(2)](https://manpages.debian.org/bookworm/manpages-dev/stat.2.en.html), [cp(1)](https://manpages.debian.org/bookworm/coreutils/cp.1.en.html), reviewed January 1, 2027.

Read next: [checkpoint reflink capacity qualification](/writing/hpc-checkpoint-reflink-cow-capacity-qualification/), [deleted-but-open checkpoint files](/writing/hpc-scratch-deleted-open-checkpoint-capacity/), [node-local scratch staging and publication](/writing/slurm-node-local-scratch-staging-result-publication/), [fio verification and synchronization boundary](/writing/fio-file-verification-sync-boundary/).

Related engineering method: [Qualify checkpoint preallocation without publishing an unwritten file](/writing/hpc-checkpoint-preallocation-keep-size-qualification/).

Related engineering method: [Qualify short copy_file_range transfers before checkpoint promotion](/writing/hpc-copy-file-range-short-transfer-admission/).
