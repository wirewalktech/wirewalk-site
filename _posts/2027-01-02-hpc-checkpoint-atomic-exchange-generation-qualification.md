---
layout: post
title: "Qualify atomic checkpoint manifest exchange and reader generations"
seo_title: "HPC Checkpoint Atomic Exchange: Manifest and Reader Validation"
description: "Test Linux pathname exchange, reader descriptor identity and rollback before promoting a checkpoint manifest on shared HPC storage."
summary: "A native temporary-directory renameat2 fixture exchanges two manifests, verifies retained reader identity and checks an intentional missing-name failure."
date: "2027-01-02T00:33:24-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-atomic-exchange-generation-qualification/
tags: [HPC, Storage, Linux, Checkpoint, Recovery, Acceptance]
content_type: Technical guide
domain: HPC storage and data movement
reference_topics: [storage, os-kernel, reliability, benchmarking]
---

Large checkpoints are often assembled under immutable generation names. An inexpensive manifest is then promoted to the name consumers use to discover the accepted generation. A conventional rename can replace that manifest, but replacing its name does not make the previous value available under the consumed staging name. If promotion needs to preserve both identities for controlled rollback, an atomic exchange is an attractive alternative. The architecture decision is whether the metadata path actually supports that operation and whether readers, restart controllers and retention policy agree about what the operation commits.

The Linux man-pages 6.20 [rename manual](https://man7.org/linux/man-pages/man2/rename.2.html) defines the Linux-specific renameat2 operation with the RENAME_EXCHANGE flag. It swaps two existing pathname entries atomically. The [open manual](https://man7.org/linux/man-pages/man2/open.2.html) distinguishes an open file description from the name through which it was acquired. These are kernel interface obligations; an HPC cluster filesystem or remote export still needs qualification against its vendor-supported kernel and client/server release. The guide is intentionally about regular manifest files. Although the syscall allows other types, a checkpoint controller should reject unexpected object types rather than depend on cross-type exchange behavior. Do not use directory exchange or a symlink as an unreviewed shortcut for committing a multi-file dataset.

## Assign immutable generations, not just filenames

Suppose a workflow produces generation 18 while consumers are successfully restoring generation 17. Write each dataset into separately controlled storage, verify a complete immutable content manifest, and calculate the digest of any dependency list. Treat the small active manifest as a pointer to a versioned namespace, not as the sole copy of the data. Avoid using paths that could resolve to arbitrary directories owned by another user, and keep both active and candidate file names in a publisher-controlled directory. Record the immutable generation identifier and digest inside the manifest. The active name alone does not identify a snapshot.

The intended lifecycle is:

| State | Required evidence |
| --- | --- |
| Generation 17 active | Known accepted manifest and all required data |
| Generation 18 staged | Candidate manifest digest, complete verified dependencies |
| Exchange requested | Two approved distinct regular files in one namespace |
| Exchange returned successfully | Read active and candidate identities; reconcile with ledger |
| Restart readiness | Independent consumer opens expected data generation and verifies correctness |
| Retirement | No active reader, retention policy met and no surviving dependency |

The exchange makes one namespace operation atomic. It is not a transaction that updates the checkpoint bytes, the scheduler record, the accounting database and the application's memory concurrently. Do not amend the manifest after computing its digest. If the replacement includes many files, the manifest must name or enumerate immutable data rather than expect all files to have changed simultaneously. Directory and file synchronization ordering belongs to a separate documented persistence protocol. Even a successful metadata call is insufficient evidence of survival across crash, power outage or remote server recovery.

A consumer which opens the old object before promotion can continue reading that identity through its existing descriptor; it does not automatically switch to the new object. A second open after exchange may resolve the new generation. Reading a manifest once, pinning its generation, and opening data through that validated generation's namespace avoids a mixed restart. For a concurrent reader discovering a new generation, verify the entire manifest, route to its shard set and check the data digest. A file descriptor is not by itself a lease that protects other dependent paths from deletion; keep explicit generation-level retention records.

Serialize publishers, or implement a separately reviewed external ownership protocol. A successful exchange does not validate that the candidate still represents the expected digest, and a blind retry is dangerous: the same two names exchange back. An operation ID plus expected pair of identities is essential for reconciliation. Before an exchange, verify names and data against the intended ledger under an agreed single-writer discipline. After a timeout or ambiguous error, reread the names and hashes from the intended view and determine whether the state is old, new or unknown. Returning success just because one observed name exists defeats the recovery protocol.

## Execute the local identity fixture

The following fixture calls glibc renameat2 directly through Python ctypes. It uses the Linux UAPI RENAME_EXCHANGE constant, 2; the explicit function declaration avoids accidental argument conversion. It requires Linux with a libc exporting renameat2 and support on the test filesystem. Use only the private temporary directory, with two tiny regular files. An unsupported interface is a test error, not a reason to emulate exchange with several independent rename operations. No filesystem is changed outside the temporary directory.

Save as exchange.py:

```python
import ctypes, errno, os, pathlib, tempfile
libc = ctypes.CDLL(None, use_errno=True)
renameat2 = libc.renameat2
renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p,
                      ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
renameat2.restype = ctypes.c_int
def exchange(dfd, a, b):
    # Linux UAPI RENAME_EXCHANGE = 2; no implicit fallback.
    if renameat2(dfd, a.encode(), dfd, b.encode(), 2) != 0:
        n = ctypes.get_errno()
        raise OSError(n, os.strerror(n))
with tempfile.TemporaryDirectory() as td:
    root = pathlib.Path(td)
    (root/"active").write_bytes(b"generation-17")
    (root/"candidate").write_bytes(b"generation-18")
    dfd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    oldfd = os.open("active", os.O_RDONLY, dir_fd=dfd)
    try:
        old_inode = os.fstat(oldfd).st_ino
        staged_inode = (root/"candidate").stat().st_ino
        assert old_inode != staged_inode
        exchange(dfd, "active", "candidate")
        assert (root/"candidate").stat().st_ino == old_inode
        assert (root/"active").stat().st_ino == staged_inode
        assert os.read(oldfd, 32) == b"generation-17"
        assert (root/"active").read_bytes() == b"generation-18"
        print("new open=18; held descriptor=17; old inode retained")
        try:
            exchange(dfd, "active", "missing")
        except OSError as err:
            assert err.errno == errno.ENOENT
        else:
            raise AssertionError("missing destination accepted")
        assert (root/"active").read_bytes() == b"generation-18"
        print("missing counterpart rejected; generation 18 unchanged")
        exchange(dfd, "active", "candidate")
        assert (root/"active").stat().st_ino == old_inode
        assert (root/"candidate").stat().st_ino == staged_inode
        print("second exchange restored original pathname identities")
    finally:
        os.close(oldfd)
        os.close(dfd)
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python exchange.py
new open=18; held descriptor=17; old inode retained
missing counterpart rejected; generation 18 unchanged
second exchange restored original pathname identities
```

The fixture used Python 3.12.16 with glibc 2.41 and a Linux 6.18.64 x86-64 runtime; the temporary mount was tmpfs. The first exchange moved the candidate identity to the active name and retained the original inode at the candidate name. An already-open descriptor still read generation 17. An exchange against a missing name failed with ENOENT and the active content remained unchanged. Finally a second deliberate exchange restored the original names. The fixed-size values are synthetic generation labels, and do not represent a measured restart speed or a crash-recovery trial. The script did not run concurrent writers or test any shared filesystem. Inode values are not globally unique identifiers across mounts, and the sample compares them only inside one local directory.

## Advance from local semantics to storage acceptance

The proposed staging test records versions and filesystem identity through read-only commands. The selected directory must already be approved for a tiny fixture; never substitute a production checkpoint directory:

```bash
uname -r
getconf GNU_LIBC_VERSION
python3 --version
findmnt -T "$TEST_DIRECTORY" -o TARGET,SOURCE,FSTYPE,OPTIONS
df -P "$TEST_DIRECTORY"
```

Before running an actual exchange on a candidate parallel filesystem, confirm that both objects resolve within the same mounted filesystem and supported metadata namespace. Linux rename can fail when old and new paths are on different mounts; even distinct mount points of one filesystem are not equivalent to a same-mount operation. On an unsupported filesystem or server, fail and use a preapproved alternative promotion protocol, never a silent three-rename emulation with a visible intermediate state. Recognize that errno from a distributed storage client may not conclusively prove that a timed-out operation failed to alter remote state. As with other metadata writes, inspect the authoritative readback before retrying.

For the shared-storage trial, run one bounded manifest writer on an isolated staging client and read from a second approved client. Prepopulate both candidate files with different hashes and identifiers known to the reviewer. Keep an existing reader consuming the old generation and a new-open observer checking the active name across a deliberately small series. Time each exchange and each reader's acceptance independently if a performance test is wanted. Record whether the metadata visibility behavior conforms to the vendor-supported contract and whether the application uses a single generation throughout its restore. Compare an agreed baseline publication method with the new method using identical data and test topology. Do not compare syscalls with application restart completion as if they were the same metric.

The correctness gate is zero unexpected identity transitions: every accepted new-open manifest has exactly one known generation and complete immutable dependencies, every retained-reader test follows its pinned manifest, and an intentionally staged bad candidate remains unaccepted. After a validated exchange, check both names from the intended consumers and independently validate a small application restart. Crash durability, server failover, namespace cache behavior and alternate export paths require separate approved failure-injection procedures; the local identity checks do not authorize them. If a consumer cannot reconcile the name it opened with the generation it is about to restore, hold further job admissions using that generation while the storage owner investigates.

For rollback, first quiesce promotion and prove both objects still have the expected identities and valid dependencies. Then a deliberately authorized second exchange can restore the old active name. New readers may already have acquired generation 18, so do not automatically delete its data on rollback. Preserve both generation manifests and their dependency records until readers and retention policy say they are no longer needed. If names or content no longer match, stop and reconcile the ledger before any additional namespace mutation. The acceptance result should list supported filesystem paths, mismatches and explicitly untested recovery cases, not a universal assertion that atomic exchange solves checkpoint durability.

Related guides: [Checkpoint no-replace publication race](/writing/hpc-checkpoint-noreplace-publication-race/), [Checkpoint generation discovery and inotify reconciliation](/writing/hpc-checkpoint-inotify-reconciliation-qualification/), and [Checkpoint retention dependency audit](/guides/checkpoint-retention-dependency-audit/).
