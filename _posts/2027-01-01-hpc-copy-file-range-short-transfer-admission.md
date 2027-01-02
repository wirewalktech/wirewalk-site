---
layout: post
title: "Qualify short copy_file_range transfers before checkpoint promotion"
seo_title: "HPC Checkpoint Transfers: copy_file_range Short Return Validation"
description: "Validate copied byte ranges, offsets, early EOF and whole-file integrity before promoting a checkpoint copied between approved HPC storage tiers."
summary: "A native local Python copy_file_range fixture observes a short return and rejects an early EOF while preserving the source."
date: "2027-01-01T23:31:36-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-copy-file-range-short-transfer-admission/
tags: [HPC, Storage, Checkpoints, Linux, Data Migration, Acceptance]
content_type: Technical guide
domain: HPC storage and data movement
reference_topics: [storage, os-kernel, reliability, benchmarking]
---

A checkpoint migration tool that replaces a user-space copy loop with an in-kernel file-copy API can reduce work in the copying process or take advantage of filesystem-specific optimizations. But a short positive return is not necessarily a failed operation, and a zero return may mean end of input rather than a complete copy. Treating the requested byte count as the transferred byte count can leave a destination with a truncated range or an unexpected gap. A checkpoint may still be parsable and yet no longer represent the simulation's accepted generation.

This guide focuses on the byte-range completion contract, not whether a particular filesystem performs reflink, server-side copy, sparse-hole preservation, remote copy or fewer physical I/O operations. The Linux man-pages 6.20 [copy_file_range interface manual](https://man7.org/linux/man-pages/man2/copy_file_range.2.html) describes the Linux system call, and the [Python 3.12 os documentation](https://docs.python.org/3.12/library/os.html#os.copy_file_range) describes the wrapper used by the local fixture. The Linux manual notes substantial implementation changes in Linux 5.3 and cross-filesystem changes in 5.19, including historical behavior on some virtual filesystems. Those differences matter more than a generic claim that Linux supports the API. Record the actual kernel, filesystem types and mount options, library and wrapper versions, and the relevant vendor support matrix for any staging targets.

## State the exact copying contract

A dataset manifest must identify an immutable approved generation, with an expected size, validation digest, and adequate evidence that the producing application committed that generation. Open the known owned source file read-only and the candidate destination with exclusive creation in an approved private staging location. Do not truncate a preexisting accepted checkpoint. If another process can still modify the source, obtaining its size once does not freeze the content. Modification timestamps and inode identity are useful observations but are not a snapshot protocol. Require the producer's publication and quiescence contract, supported storage snapshot or an otherwise validated immutable source as appropriate. Protect the source and destination path resolution from untrusted writable directory components.

The copy API may return fewer bytes than requested without error. A correct loop advances source and destination offsets by the actual returned byte count and retries only the remaining bounded range. When explicit offsets are used in Python, the initial file positions are not advanced by the wrapper. An implicit-offset implementation has different ownership of cursor state; do not mix implicit and explicit updates unless the contract is explicit. Treat zero before the expected range is complete as an error; it is not a reason to spin forever trying to make progress. For positive returns, check against the approved remaining length.

| Event | Correct handling |
| --- | --- |
| Positive full return | Advance by returned count |
| Positive short return | Advance by returned count and continue if more expected |
| Zero before expected boundary | Fail, retain provenance and do not promote |
| System call error | Classify error and follow documented recovery or fallback policy |
| All ranges complete | Verify destination length, digest and application result separately |
| File synchronization succeeds | Synchronization requested at that boundary; validate actual storage durability separately |

A production implementation should request the minimum of the approved remaining bytes and a chosen upper bound. The local example intentionally issues an oversized final request against a controlled exact-size source so its return values demonstrate the short transfer boundary. Use that only in the fixture. Never use an oversized request against a potentially growing source if a specified logical range must be copied. Ensure each generated range has exactly one owner if multiple threads or ranks copy disjoint regions. A coverage metadata ledger for concurrent work should account for actual byte ranges, not number of worker tasks completed. Reconcile gaps, duplicates and errors before digest verification.

## Execute a small local boundary test

The script requires Python 3.12 on Linux and local storage supporting the interface. It creates its own temporary directory, generates a small deterministic immutable payload, transfers it with explicit offsets, syncs the candidate file and checks exact size and bytes. It uses exclusive creation and no existing external paths. The second test asks for one more byte than the true source length and expects a zero before that approved boundary. A managed storage service may behave differently, and this test is not a benchmark or a power-failure durability test. If the syscall is unsupported on a local system, it can fail rather than fabricate a successful path; inspect the error and keep the source.

Save as copy_range.py:

```python
import os, hashlib, tempfile, pathlib
def transfer(src, dst, expected, chunk=32768):
    infd = os.open(src, os.O_RDONLY)
    try:
        outfd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            copied = 0
            calls = []
            while copied < expected:
                request = chunk  # deliberately oversized final request
                got = os.copy_file_range(infd, outfd, request,
                                         offset_src=copied, offset_dst=copied)
                calls.append((request, got))
                if got <= 0 or copied + got > expected:
                    raise ValueError(f"invalid transfer at {copied}: {got}")
                copied += got
            assert os.lseek(infd,0,os.SEEK_CUR) == 0
            assert os.lseek(outfd,0,os.SEEK_CUR) == 0
            os.fsync(outfd)
            assert os.fstat(outfd).st_size == expected
            return calls
        finally:
            os.close(outfd)
    finally:
        os.close(infd)
with tempfile.TemporaryDirectory() as tmp:
    d = pathlib.Path(tmp)
    s, t = d/"source", d/"candidate"
    payload = bytes(range(251))*293 + b"abcdefghij"
    s.write_bytes(payload)
    calls = transfer(s,t,len(payload))
    assert t.read_bytes() == payload
    print("actual size",len(payload),"calls",calls)
    print("SHA256 match", hashlib.sha256(t.read_bytes()).hexdigest() ==
          hashlib.sha256(payload).hexdigest())
    try:
        transfer(s,d/"incomplete",len(payload)+1)
    except ValueError as err:
        print("early EOF rejected:",err)
    else:
        raise AssertionError("short source escaped")
    print("source preserved; only private fixture paths written")
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python copy_range.py
actual size 73553 calls [(32768, 32768), (32768, 32768), (32768, 8017)]
SHA256 match True
early EOF rejected: invalid transfer at 73553: 0
source preserved; only private fixture paths written
```

The local test ran with Python 3.12.16 on Linux 6.18.64, with the temporary-directory backing mount reported as tmpfs. The observed final positive count was smaller than requested because the input ended in that range. In the second case the next call returned zero because there was no further input. The fixture explicitly detected the incomplete transfer. It also verified that the ordinary descriptor positions remained zero while the explicit offsets advanced independently. This is not proof that another filesystem will choose the same internal transfer segmentation. Both cases use local private paths and the script exits without promoting anything. It does not test cross-filesystem support, network bandwidth, data-server caching, block allocation or persistence across failure.

## Build a real candidate test matrix

On approved staging hosts, record the versions, source and destination mount types and expected identities before running any file-copy test. These are proposed read-only commands; substitute authorized synthetic test directory paths, not actual checkpoint locations:

```bash
uname -r
python3 --version
findmnt -T "$SOURCE_TEST_DIR" -o TARGET,SOURCE,FSTYPE,OPTIONS
findmnt -T "$DEST_TEST_DIR" -o TARGET,SOURCE,FSTYPE,OPTIONS
df -P "$SOURCE_TEST_DIR" "$DEST_TEST_DIR"
```

The two mounts might use different filesystems or the same type with different capabilities. Do not assume the kernel can copy across them or that remote offload is supported. A filesystem that presents a virtual file may require another read method; the documented Python wrapper warns against special pseudo-filesystems. Record unsupported operations as explicitly different path outcomes. A planned fallback may use a reviewed read/write loop (with short reads and writes correctly handled), but it should start in a fresh owned candidate or resume from an independently verified exact boundary. Do not unknowingly continue after a partial copy error using the wrong offsets. ENOSPC, an input I/O error and unsupported operation require different responses; do not mask them automatically with expensive retries.

Choose a small dense manifest first, varying source sizes at chunk edges and verifying every byte, not just aggregate length. Use the same known input for a baseline conventional copy and the candidate API. Record logical expected and observed bytes, actual transferred ranges, number of calls, source and target capacity and I/O errors. Observe elapsed time only after correctness. Repeat with representative bounded synthetic files under approved background load. To evaluate sparse allocation or shared extents, add a separate capacity and copy-on-write test; the byte oracle alone cannot answer those questions. For cross-host or parallel filesystem behavior, perform the readback via the intended consumer's mount and namespace. Record application restart correctness from the exact copied generation, which can catch semantic dependency omissions beyond file bytes.

Distinguish copying from acceptance: file synchronization is one part of a documented publication protocol, and the destination directory and manifest may require additional synchronization and verified namespace operations. No overwrite of the previous known-good generation should occur. Maintain sufficient scratch capacity for temporary candidates and allow room for a fallback with ordinary allocated blocks. Fail early if the destination's quota is insufficient; a later truncated-file failure cannot justify deleting the source. On a failed test, stop copy workers, keep diagnostic coverage evidence, remove only the test's own candidate after authorized review, restore the known-good transfer policy and repeat the small correct payload path. Production operations require owner-approved maintenance and recovery steps. The local fixture did not copy a production checkpoint.

Related guides: [Sparse checkpoint copy capacity qualification](/writing/hpc-sparse-checkpoint-copy-capacity-acceptance/), [Checkpoint no-replace publication race](/writing/hpc-checkpoint-noreplace-publication-race/), and [Distributed AI checkpoint storage restart tests](/writing/distributed-ai-checkpoint-storage-restart-testing/).
