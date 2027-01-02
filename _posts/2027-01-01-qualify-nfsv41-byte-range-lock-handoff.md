---
layout: post
title: "Qualify NFSv4.1 byte-range lock handoff between HPC clients"
seo_title: "NFSv4.1 byte-range locking and data handoff: HPC acceptance test"
description: "A two-client NFSv4.1 acceptance fixture verifies conflicting advisory locks, generation visibility and checksummed record handoff."
summary: "Test cooperating client ownership and data visibility before relying on file-based coordination across a cluster."
date: "2027-01-01T15:28:37-05:00"
category: Storage
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/qualify-nfsv41-byte-range-lock-handoff/
tags: [HPC, NFSv4.1, Storage, File locking, Reproducibility]
content_type: Technical guide
domain: Distributed storage
---

Throughput and metadata tests alone cannot establish correct file ownership transfer between HPC clients. For data workflows that rely on POSIX byte-range locking, a successful locking call does not necessarily prove a reader on another node observed the intended bytes after ownership changed. Test lock exclusion and record validation together.

The relevant primary specification is [RFC 8881, NFSv4.1](https://www.rfc-editor.org/rfc/rfc8881.html), issued August 2020. Section [10.3.2](https://www.rfc-editor.org/rfc/rfc8881.html#section-10.3.2) specifies client cache revalidation for a newly acquired lock range and handling of modified data before release of a write lock. Section [9.1.2](https://www.rfc-editor.org/rfc/rfc8881.html#section-9.1.2) distinguishes advisory and mandatory lock semantics. The probe below deliberately uses cooperating processes and explicit synchronization, not arbitrary noncooperating writes. The local result is a fixture behavior check, not evidence of NFS server implementation or crash durability.

## Preconditions

Obtain a vendor-approved NFSv4.1 test export, dedicated directory and two separate authorized Linux client nodes. Do not use production data or an active application's files. Confirm hardware, client kernel, export and server software versions; capture the actual negotiated protocol and mount options on each client. In a dedicated owner-controlled directory, use a unique new file on the same export, accessible to the same test user on both clients. Confirm consistent user mapping and permissions; do not change mount or export policies for this probe.

```bash
uname -r
P=/approved/test/path
findmnt -T "$P" -o SOURCE,FSTYPE,OPTIONS
nfsstat -m
python3 --version
```

Check that both mounts are actually NFSv4.1 and use the intended export; the Linux [nfs(5) manual](https://man7.org/linux/man-pages/man5/nfs.5.html) documents supported mount option semantics. Do not run the test with local-only locking in place of the intended server-coordinated behavior. Collect approved test evidence without recording credentials, confidential paths or unrelated workload information. Use a timeout and stop on unexpected transport, locking or I/O failures.

## The handoff fixture

Use a 40-byte record containing an eight-byte big-endian unsigned generation and the SHA-256 digest of those generation bytes. The test does not implement a production file format or a crash-safe transaction log. The hash catches wrong generations or incomplete records; it does not imply authentication.

Save the following as `probe.py` on the two approved client nodes. Both must use identical code and the same shared test file.

```python
import sys, os, fcntl, hashlib, struct, errno
SIZE = 40
def record(n):
    raw = struct.pack(">Q", n)
    return raw + hashlib.sha256(raw).digest()
def valid(fd,n):
    if os.pread(fd,SIZE,0) != record(n):
        raise SystemExit("wrong generation or torn record")
mode,path,generation=sys.argv[1:]
n=int(generation)
if mode not in ("init","hold","blocked","read"):
    raise SystemExit("unknown mode")
flags=os.O_RDWR | (os.O_CREAT|os.O_EXCL if mode=="init" else 0)
fd=os.open(path, flags, 0o600)
try:
    try:
        fcntl.lockf(fd, fcntl.LOCK_EX|fcntl.LOCK_NB, SIZE, 0, os.SEEK_SET)
    except OSError as e:
        if mode=="blocked" and e.errno in (errno.EACCES,errno.EAGAIN):
            print("contending range lock denied")
            sys.exit(0)
        raise
    if mode=="blocked":
        raise SystemExit("unexpected lock grant")
    if mode in ("init","hold"):
        if os.pwrite(fd,record(n),0)!=SIZE:
            raise SystemExit("short write")
        os.fsync(fd)
    valid(fd,n)
    print(f"{mode}: validated generation {n}", flush=True)
    if mode=="hold":
        # Operator releases only after independent contender has exited.
        # Run beneath a timeout on test nodes; a timeout is not a pass.
        if sys.stdin.readline().strip()!="release":
            raise SystemExit("aborted hold")
    fcntl.lockf(fd,fcntl.LOCK_UN,SIZE,0,os.SEEK_SET)
finally:
    os.close(fd)
```

Only participating processes that obtain the corresponding range lock may access the protected record in this fixture. The writer checks the exact write length and calls `fsync` before unlocking; the reader verifies the expected record under its own lock. The contender checks only the documented nonblocking lock-denial error classes, never treating unrelated transport or permission errors as a pass. The generation must remain between zero and the unsigned 64-bit maximum.

## Run it as a two-node acceptance test

Choose a new filename, following the approved directory ownership rules. In client A:

```bash
F=/approved/test/path/lock-probe-unique
python3 probe.py init "$F" 0
timeout 60s python3 probe.py hold "$F" 1
```

After the holder prints the validated generation, keep it waiting for input. On client B, using its own path to the same export and record, run:

```bash
F=/approved/test/path/lock-probe-unique
timeout 15s python3 probe.py blocked "$F" 1
```

A conflicting lock must be denied while A is still holding it. Confirm the contender exited successfully, then type `release` and press Enter in A's waiting process. Verify that A exits normally. On B:

```bash
timeout 15s python3 probe.py read "$F" 1
```

The reader must acquire the lock and verify precisely the generation and digest written by A. Repeat with increasing generations and reverse client roles. Check exit statuses and capture the exact operation order, e.g. holder acquired, contender denied, holder released, reader acquired, reader validated. If the holder's 60-second timeout expires early, the test is invalid rather than evidence of successful exclusion; increase the authorized test allowance or coordinate the operators more promptly. Do not force-open, delete or overwrite a potentially active test file. After both test clients have closed it and the test is complete, remove only the approved unique fixture.

Wirewalk executed this same Python 3.12.16 fixture on January 1, 2027 using separate local subprocesses and a temporary local filesystem. Actual output:

```text
init: validated generation 0
hold: validated generation 1
contending range lock denied
read: validated generation 1
separate local processes: PASS
```

The observed checks establish local fixture behavior only. They are not results from an NFS mount, separate physical nodes, or a storage appliance.

## Make failures actionable

| Observation | Acceptance response |
| --- | --- |
| A holds the lock, but B gets a conflicting grant | Hold acceptance; confirm both clients refer to the same file/export, effective locking mode and supported protocol. |
| B is denied by an unrelated I/O or transport error | Inconclusive; investigate connectivity or permissions and repeat correctly. |
| B sees the wrong generation or digest after successful ownership transfer | Hold acceptance; retain raw evidence and ask the server/client vendors to investigate coherency or integration. |
| A or B hangs or exceeds the declared deadline | Fail the latency objective if the sequence remained valid, otherwise mark the trial inconclusive. Investigate and retest without forced recovery on a shared system. |
| All ordered handoffs pass | Evidence for this cooperating, healthy-state workload and configuration only. |

Advisory locks are not a mechanism for excluding noncooperating processes. The probe does not exercise failover/reclaim, client restart, lease expiry, client cache modes not used by the test, mandatory access enforcement, application-specific byte-range concurrency, server power failure or physical persistence after a storage fault. Require separate approved nonproduction tests if those are contractual requirements; never induce failures on a production cluster.

For storage path qualification beyond lock behavior, see [Validate the pNFS data path for HPC and AI datasets](/writing/nfs-pnfs-data-path-validation-for-hpc/) and the [engineering field library](/guides/engineering-field-library/).

Related engineering method: [Qualify open-file-description lock lifetimes before sharing HPC checkpoint writers](/writing/hpc-open-file-description-lock-lifetime-qualification/).
