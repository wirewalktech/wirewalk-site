---
layout: post
title: Qualify shared and private mapped writes before accepting checkpoint shards
seo_title: 'HPC Mapped Checkpoints: MAP_SHARED, MAP_PRIVATE and Sync Validation'
description: Separate process-visible mapped writes from file-visible checkpoint data,
  qualify the sync boundary and independently verify the intended shard.
summary: A native Python mmap fixture contrasts copy-on-write and shared writes, flushes
  and syncs the shared file, and validates every byte after reopen.
date: "2027-01-02T01:31:56-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-mapped-writeback-qualification/
tags:
- HPC
- Checkpoint
- mmap
- Linux
- Storage
- Correctness
content_type: Technical guide
domain: HPC storage and recovery
reference_topics:
- storage
- os-kernel
- reliability
- benchmarking
---

Scientific codes and analysis pipelines sometimes use memory-mapped files as an efficient way to address large arrays, including arrays staged for later restart or handoff to another process. A writer can observe changed values in its own mapping while the corresponding file remains unchanged. An acceptance test that examines only the producer's view can therefore incorrectly admit a checkpoint. The correctness question is whether the intended mapping semantics and publication sequence produce a reproducible file state for the next consumer, not whether it looks fast when the producer reads it.

The [Linux man-pages 6.20 mmap(2) documentation](https://man7.org/linux/man-pages/man2/mmap.2.html) describes MAP_SHARED as sharing updates with other processes mapping the same region and carrying file-backed changes through to the underlying file. MAP_PRIVATE instead creates a private copy-on-write mapping: changes are not carried through to the underlying file. The [msync(2) documentation](https://man7.org/linux/man-pages/man2/msync.2.html) specifies MS_SYNC as requesting an update and waiting for it to complete; the [fsync(2) documentation](https://man7.org/linux/man-pages/man2/fsync.2.html) describes synchronization of file data and relevant metadata. The Python 3.12 [mmap documentation](https://docs.python.org/3.12/library/mmap.html) exposes matching access modes ACCESS_WRITE and ACCESS_COPY and a flush method. The explicit source baseline matters: platform-specific flush contracts and page-alignment rules can differ.

This article applies to an ordinary, file-backed regular mapping in an approved Linux environment, not accelerator-resident memory, the semantics of persistent-memory DAX hardware, a storage vendor's durability contract or a distributed transaction. A successful local file reopen does not imply the file survived a power failure, remote server loss or controller restart.

## Define the commit boundary before measuring it

For a checkpoint shard, distinguish four observations: whether the application calculated the correct new bytes; whether writes are visible through its current mapping; whether the underlying file contains the intended bytes; and whether the approved persistence and restart contract has been satisfied. They are not interchangeable. On Linux the underlying page cache can expose changes before synchronization completes. Consequently, a second reader observing updated bytes is a data visibility check, not a durability measurement.

A mapped producer should record the exact access or mapping mode, coordinate gross storage capacity and logical file length, identify the immutable checkpoint generation, and define whether partial updates are allowed or must occur against a private staging copy. A writer using a copy-on-write private mapping may intend to test a perturbation without changing an input dataset; seeing the perturbed data is then correct behavior. But if that mapping is being used as the only means of updating a persistent checkpoint file, it does not establish a new persistent generation. A sync call cannot be presumed to turn a private mapping into a shared one.

| Boundary | What it establishes | What remains to be proven |
| --- | --- | --- |
| Read the producer mapping | Current address-space contents | Whether any change reached the file |
| File read through independent descriptor | File-visible contents with the observed cache state | Persistence across failure, correct generation identity |
| Documented mapped-range synchronization and file sync | Completion of the requested local synchronization operations | Filesystem/device and service-level failure guarantees |
| Accepted generation manifest | The referenced immutable shard identity and intended membership | Correctness of restart and protection against premature retirement |
| Restart after approved failure scenario | Tested restoration window and scientific result | Untested failure combinations or scaled workload performance |

For multi-rank outputs, avoid writing the same bytes from independently mapped workers without an application-level ownership and synchronization protocol. Even disjoint logical updates can affect common pages and have ordering dependencies. Mapped page synchronization is not an all-rank commit, a consistency barrier for a scientific solver, or an ordering protocol for metadata held in another file. A mapped producer can also fault if the backing file is truncated while it is in use. Size the file before mapping, prevent another writer from shrinking it, use the application's supported access pattern and release mappings before the generation is retired. Do not deliberately trigger SIGBUS in an operational allocation.

The synchronization order for a whole checkpoint needs its own explicit contract. Synchronizing the mapped range and associated backing file may be appropriate under the filesystem's documented semantics; presenting a finalized filename or atomically replacing a small manifest requires separate namespace persistence considerations, including directory metadata where applicable. A parent directory fsync is not performed by the local fixture because it does not test a crash-safe namespace commit.

## Execute a two-page known-answer fixture

This bounded fixture runs using Python 3.12 with an ordinary file in a private temporary directory. Determine the OS page size dynamically and create exactly two pages of a known byte value. Map the whole test file using ACCESS_COPY and modify four bytes in its second page; check that the mapping contains the new value while the underlying file has not changed. Close that mapping and reopen it separately with ACCESS_WRITE. Write a different four-byte value at the same position, flush the second page at a page-aligned offset and explicitly call fsync on the backing descriptor. Check both the modified bytes and an unchanged position, close everything, reopen separately and verify the entire file. The distinct values make an incorrect mapping mode visible.

The operation is intentionally tiny, creates no reusable system state, needs no admin rights and never alters a file outside the privately created directory. Save as mapping.py. The exact Python fixture was executed on Linux 6.18.64 with Python 3.12.16 on temporary tmpfs, not on parallel storage or a durable physical device. tmpfs is sufficient to establish the mapping and file-visible byte distinction here; it cannot demonstrate persistence across reboot. The measured observations below are byte assertions and actual call completion only.

```python
import mmap, os, pathlib, tempfile
with tempfile.TemporaryDirectory() as td:
    p = pathlib.Path(td) / "shard"
    n = mmap.PAGESIZE
    p.write_bytes(b"A" * (2*n))
    with p.open("r+b") as f:
        with mmap.mmap(f.fileno(), 2*n,
                       access=mmap.ACCESS_COPY) as cow:
            cow[n:n+4] = b"copy"
            assert cow[n:n+4] == b"copy"
            assert os.pread(f.fileno(), 4, n) == b"AAAA"
            print("private view=copy; file offset still=AAAA")
        with mmap.mmap(f.fileno(), 2*n,
                       access=mmap.ACCESS_WRITE) as shared:
            shared[n:n+4] = b"live"
            shared.flush(n, n)
            os.fsync(f.fileno())
            assert os.pread(f.fileno(), 4, n) == b"live"
            assert os.pread(f.fileno(), 4, 0) == b"AAAA"
            print("shared view flushed; file offset=live; first page unchanged")
    data = p.read_bytes()
    assert len(data) == 2*n and data[n:n+4] == b"live"
    assert data[:n] == b"A"*n and data[n+4:] == b"A"*(n-4)
    print("independent reopen verified every byte")
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python mapping.py
private view=copy; file offset still=AAAA
shared view flushed; file offset=live; first page unchanged
independent reopen verified every byte
```

The copy-on-write observation is expected: we changed the private address-space view without modifying the file. The shared mapped change became file-visible and both requested synchronization interfaces completed. The independent reopen proves that only the intended four bytes survived into that file view. It does not prove that a storage controller persisted the data, nor does it rank one mapping mode as faster. The fixture intentionally avoids flushing the private mapping: its purpose is to establish that its permitted writes do not carry through to the file, not to compare the behavior of flush calls on all kinds of mappings.

## Adapt the test to an accepted HPC storage class

Read-only preflight for the authorized disposable staging mount:

```sh
uname -r
python --version
getconf PAGESIZE
findmnt -T "$APPROVED_STAGE" -o TARGET,SOURCE,FSTYPE,OPTIONS
```

These deployment commands are proposed, not executed on a target cluster. Pin the interpreter, native mapping mode, client kernel and remote filesystem release, backing-file size and mount visibility. Do not substitute a different Python mode or platform default after the validation. Confirm that the vendor and application support mapped writes in this environment. Run only after making a unique temporary directory under APPROVED_STAGE, with bounded sizes and permission from the storage operator; keep all preexisting outputs and manifests untouched. Explicitly validate each mode and include a negative known-answer case where the private view diverges from the independent file view.

If a larger test is justified, use one controlled writer and one independent readback worker first. To isolate cache and visibility effects, record exact job placement and whether the reader is on the writing process, another process on the same host or another approved client. Only then test intended independent rank ownership and simultaneous writers, using disjoint synthetic generation paths and small file sizes. Compare file-level member counts, logical sizes and content digests to an independently computed reference. For solver restart, also compare a documented state invariant, such as starting iteration, conserved quantity or a tolerance-based residual, not only a process exit code. Test sets must be labeled as modeled, local or target measured according to what actually ran.

For benchmarking, measure separately the producer write interval, mapped-range flush interval, file synchronization interval, validation readback interval and end-to-end accepted generation time. The denominator should be accepted logical work or intended bytes, not the time spent only in the mapped write loop. Record storage cache conditions instead of asserting that reopen or unmap invalidates all caches. Do not use system-wide cache drops in a shared cluster to create an artificial cold condition. If the real acceptance contract requires a controlled storage-failure test, arrange that with the owner in an isolated approved environment and record the exact client/server/device scenario; a tmpfs fixture cannot substitute for it.

Hold the release if private writes are incorrectly treated as persistent, a sync call fails, the file changes unexpectedly, a target profile is unsupported, or the reader and application do not validate the same immutable generation. If the new mapping approach is not supported, revert the test deployment to the previously supported explicit file writer, maintain the previous checkpoint protocol, and quarantine the failed synthetic output rather than overwriting the accepted generation. Delete only the private fixture directory when complete.

Related methods: [fio completion and readback](/writing/fio-file-verification-sync-boundary/) separates submission and verified storage I/O boundaries, while [NumPy memory-map schema qualification](/writing/numpy-memmap-binary-schema-admission/) addresses interpretation of typed array bytes once the data is available. Neither substitutes for filesystem-specific persistence verification.

Related engineering method: [Qualify sealed node-local HPC payloads before worker handoff](/writing/hpc-memfd-immutable-payload-seal-qualification/).
