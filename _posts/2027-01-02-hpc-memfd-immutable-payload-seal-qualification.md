---
layout: post
title: Qualify sealed node-local HPC payloads before worker handoff
seo_title: 'HPC Shared-Memory Handoff: Linux memfd Seal Acceptance'
description: Validate memfd write, resize and mapping boundaries before accepting a node-local scientific or inference payload.
summary: An executed Linux fixture demonstrates that F_SEAL_FUTURE_WRITE is insufficient while a writable mapping survives, then tests complete content and size seals.
date: "2027-01-02T02:33:32-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-memfd-immutable-payload-seal-qualification/
tags: [HPC, Linux, Shared memory, memfd, Acceptance, Integrity]
content_type: Technical guide
domain: HPC systems and workload admission
reference_topics: [os-kernel, reliability, parallel-programming, benchmarking]
---

Some AI serving workers load the same node-local tokenizer tables or packed CPU weights; scientific pipelines similarly exchange numerical coefficient blocks and read-only lookup arrays. An anonymous memory-backed file can avoid pathname races and provide each process a handle to a shared payload. A fast local handoff is valuable only when a consumer knows that the object it validates is the same object it will subsequently consume. In heterogeneous pipelines the producer may still hold a writeable memory mapping when the first reader starts decoding a header. Calling a dataset immutable does not make its storage immutable.

This guide is about **node-local Linux file descriptor and byte ownership**, not GPU memory, distributed shared memory, storage durability, encryption, or zero-copy performance. A process transferring a descriptor to another authorized process needs a generation, format and size contract independent of the descriptor number itself; a process-local file descriptor can be recycled. The [Linux man-pages 6.20 memfd_create(2)](https://man7.org/linux/man-pages/man2/memfd_create.2.html) documents the anonymous regular-file-like object and flags. Its backing storage is temporary and freed when references disappear. For immutability, create the file with MFD_ALLOW_SEALING: without it the initial seal set contains F_SEAL_SEAL, which prohibits adding useful seals subsequently.

The [F_ADD_SEALS(2const) manual](https://man7.org/linux/man-pages/man2/F_ADD_SEALS.2const.html) describes seals as inode properties rather than per-descriptor access modes; they are additive and cannot be removed. F_SEAL_FUTURE_WRITE, available since Linux 5.1, prevents ordinary writes and new shared writable mappings but still permits updates through shared writable mappings that existed before the seal. F_SEAL_WRITE is stronger: a pre-existing shared writable mapping prevents adding it. F_SEAL_SHRINK and F_SEAL_GROW separately constrain file length. A direct write seal alone is not a complete fixed-size payload specification.

## Admission contract for the consumer

Define a staging state, a sealed state and a published state. Only one producer owns writable mappings while building a synthetic or new-generation payload. It knows the exact serialized layout, endianness, section offsets, lengths and expected digest. All asynchronous producers must have completed (not merely enqueued a copy) before writable mappings are unmapped. The coordinator then adds content and length seals, checks the returned seal bitmask, validates the known header and digest, and offers the descriptor together with an independent generation record to authorized readers.

The seal operation applies to the file, including handles retained by other processes. A child process retaining a writable mapping can prevent the write seal; a closed descriptor does not necessarily imply the associated mapping has disappeared. Treat EBUSY as an admission failure, not a signal to silently publish with a weaker seal. F_SEAL_FUTURE_WRITE may be useful for a different single-writer policy, but that policy explicitly continues to permit its old writable mappings. A reader cannot infer immutable bytes simply because new writes to its descriptor fail.

| Evidence | Required interpretation |
| --- | --- |
| Anonymous file descriptor created | Local object exists; no durability or immutability established |
| Expected byte range and generation computed | Producer has a reference result; another process may still change data |
| Future-write seal present | New write paths restricted, older writable mapping may remain |
| Write plus grow and shrink seals present | Object bytes and length protected against the documented modifications |
| Seal set and digest verified by consumer | File identity/content contract for this generation, not proof of payload correctness beyond the selected reference |

Record firmware, runtime and Linux kernel details for a deployment because memory accounting, security policy and libraries all influence which allocation path is supported. A memfd can consume host memory or swap depending on the deployment and memory limits; do not use the size of accelerator memory as its budget. Reserve headroom for building a new generation while old readers retain their references. Handoff over a local IPC mechanism must authenticate or authorize the peer under the service design; seals do not restrict reads, hide secrets or validate the identity of the producer.

## Native negative and positive controls

Run this small fixture only in an isolated Linux environment where anonymous temporary files are allowed, using Python 3.12. The [Python 3.12 os documentation](https://docs.python.org/3.12/library/os.html) exposes memfd_create, pwrite and pread; [fcntl](https://docs.python.org/3.12/library/fcntl.html) calls the kernel file-control interface. The local interpreter omitted the symbolic seal constants, so the script uses values from the [Linux v6.18 fcntl UAPI header](https://raw.githubusercontent.com/torvalds/linux/v6.18/include/uapi/linux/fcntl.h) and [generic base definition](https://raw.githubusercontent.com/torvalds/linux/v6.18/include/uapi/asm-generic/fcntl.h). This exact x86-64 Linux fixture is not portable code for every operating system or ABI; use installed target headers or symbolic constants where available, and confirm values on any new platform.

The fixture was executed on Linux 6.18.64, Python 3.12.16. It writes a 4096-byte buffer, first attempts the strong seal while a shared mapping is active, then proves that F_SEAL_FUTURE_WRITE still permits a byte to be changed via that mapping. It releases the mapping, installs the final seals, rejects three mutation attempts and reads the complete expected byte sequence through a read-only mapping. It needs no GPU, network, privileged command or filesystem changes. Save as memfd.py.

```python
import errno, fcntl, hashlib, mmap, os

# Linux v6.18 UAPI; this interpreter omits the symbolic constants.
ADD, GET = 1033, 1034
SEAL, SHRINK, GROW, WRITE, FUTURE = 1, 2, 4, 8, 16
def denied(fn, expected):
    try:
        fn()
    except OSError as exc:
        assert exc.errno == expected, exc
        return
    raise AssertionError("operation unexpectedly succeeded")

fd = os.memfd_create("wirewalk-message", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
try:
    original = b"A" * 4096
    assert os.write(fd, original) == len(original)
    with mmap.mmap(fd, len(original), access=mmap.ACCESS_WRITE) as view:
        denied(lambda: fcntl.fcntl(fd, ADD, WRITE), errno.EBUSY)
        print("write seal with active writable mapping: EBUSY")
        fcntl.fcntl(fd, ADD, FUTURE)
        denied(lambda: os.pwrite(fd, b"B", 0), errno.EPERM)
        view[0:1] = b"C"
        assert os.pread(fd, 1, 0) == b"C"
        print("future-write seal still permits earlier mapping edits")
    fcntl.fcntl(fd, ADD, SHRINK | GROW | WRITE | SEAL)
    assert fcntl.fcntl(fd, GET) & 31 == 31
    denied(lambda: os.pwrite(fd, b"X", 0), errno.EPERM)
    denied(lambda: os.ftruncate(fd, 1), errno.EPERM)
    denied(lambda: os.ftruncate(fd, 4097), errno.EPERM)
    expected = b"C" + original[1:]
    with mmap.mmap(fd, len(expected), access=mmap.ACCESS_READ) as reader:
        assert reader[:] == expected
        print("immutable readback:", hashlib.sha256(reader[:]).hexdigest())
    print("write, shrink, grow after final seal: denied")
finally:
    os.close(fd)
```

```console
$ python memfd.py
write seal with active writable mapping: EBUSY
future-write seal still permits earlier mapping edits
immutable readback: b930977add8dcceffad3084c436de3483ce673ae646195a8f5245d691fbff1af
write, shrink, grow after final seal: denied
```

The observed changed first byte is deliberate; the final hash is derived from the complete known byte array, not an estimate of sharing or memory speed. The first failed write-seal call and the direct-write rejection are both necessary negative controls. A test that adds only F_SEAL_FUTURE_WRITE and attempts pwrite would miss the demonstrated path by which a previously mapped writer can change data.

## Qualification in an isolated worker pool

1. Inventory the actual producer, IPC receiver, worker lifetime and host-memory budget. Confirm Linux and application support for this mode. Start with a small synthetic payload encoding a fixed header and array of known values; do not use client or model secrets. Keep the original implementation available as fallback.
2. Record the old generation, outstanding readers and any outstanding device-to-host transfers. Apply the handoff only after the final producer synchronization and writable mapping release. Drain additional producer references before adding final seals. Never terminate existing jobs solely to clear an unexpected outstanding mapping.
3. Verify F_GET_SEALS, file length, expected generation and hash in the receiving process before it accepts the object. Match serialized shape and version to its parser, verify bounds before indexing, and compare a small independent computed output to a known reference. Validate correct association of every received descriptor with its generation; descriptor numbers are process local.
4. In the test pool, repeat with a retained writable mapping, an old generation and a deliberately wrong digest. Each should cause deterministic rejection at its own boundary. Test cleanup after rejection and reader exit, and report native memory accounting separately from bytes in the file. Check a second subsequent generation while the original readers are still alive.
5. Measure completion time, host allocation high-water mark and parallel reader throughput only after the correct generation is accepted. Compare to the incumbent copy-based baseline with the same payload and readers, including seal and validation overhead. No such throughput or memory-residency number was measured here.

Fail if the required seals cannot be obtained or the generation, length or digest differs. If sealing fails during staging, close the candidate and keep the previously validated generation or original delivery path; do not try to undo inode seals or mutate an accepted file. A fresh memfd must be produced for every update. Document who may retire the final reference, and how the worker proves no result was accepted from a partially built object.

For neighboring boundaries, see [mapped checkpoint writeback](/writing/hpc-checkpoint-mapped-writeback-qualification/) for visibility versus persistence, [worker pidfd completion](/writing/hpc-worker-pidfd-completion-qualification/) for lifecycle identity, and [GPU IPC generation ownership](/writing/cuda-ipc-export-generation-ownership-acceptance/) for a distinct device-memory API contract. A sealed host buffer is not a durable checkpoint or an accelerator export handle.

Related engineering method: [Qualify fs-verity identity for immutable HPC reference datasets](/writing/linux-fsverity-immutable-dataset-admission/).
