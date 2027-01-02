---
layout: post
title: "Qualify open-file-description lock lifetimes before sharing HPC checkpoint writers"
seo_title: "HPC Checkpoint Locking: Open File Description Lifetime Validation"
description: "Validate Linux advisory byte-range lock ownership, duplicate descriptors and final-close behavior before adopting a cooperative HPC writer guard."
summary: "A native temporary-file C fixture compares process-associated and open-file-description lock behavior, including an unrelated close and a surviving duplicate."
date: "2027-01-02T00:33:24-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-open-file-description-lock-lifetime-qualification/
tags: [HPC, Linux, Storage, Checkpoint, Concurrency, Acceptance]
content_type: Technical guide
domain: HPC storage and runtime correctness
reference_topics: [storage, os-kernel, parallel-programming, reliability, benchmarking]
---

A scientific workflow often has several helpers around one checkpoint writer: a metadata parser, compressor, periodic health monitor and restart manager. If a cooperative lock is used to serialize access, the lifetime of the lock becomes part of the correctness protocol. In a process using classic POSIX record locks, closing a different descriptor to the same file can unexpectedly remove the process's locks on that file. A library that opens and closes a descriptor simply to inspect metadata can therefore change what another cooperating process considers a valid writer. Making lock acquisition fast will not fix that ownership error.

The Linux man-pages 6.20 [fcntl locking manual](https://man7.org/linux/man-pages/man2/fcntl_locking.2.html) documents traditional process-associated and Linux open-file-description byte-range locks (Linux 3.15 onward for OFD locks). The [open manual](https://man7.org/linux/man-pages/man2/open.2.html) defines the relationship among file descriptors and the open file description. This distinction matters because two separate open operations may refer to the same underlying file but create different open file descriptions, while a duplicate descriptor refers to the same open file description. Linux-specific operation availability is not proof of supported behavior on a remote client/server combination. Record filesystem release and mount options here, and qualify on the actual deployment.

## Make the ownership lifecycle explicit

A traditional fcntl record lock belongs to the process and is associated with a region of a particular file. Closing any descriptor referring to that file in the locking process releases the process's locks on that file, even if the descriptor being closed was not the descriptor through which the lock was established. A child created by fork does not inherit those traditional process record locks. This lock family also does not make independent threads of one process independent contenders for the same region.

An open-file-description lock instead associates the lock with the open file description. Distinct descriptions can conflict even in a single process; a duplicated descriptor and a descriptor inherited through fork can refer to the same description. Closing one reference is not sufficient to release a lock that remains held by another reference. The last close of that open file description releases its locks; the application can also deliberately unlock an owned range. An OFD locking command requires that the submitted struct flock l_pid field be zero. Use platform headers and constants rather than guessing a system call number or packing a C structure with guessed offsets. The two Linux lock types can conflict for the same range; do not design a migration assuming they create isolated locking worlds.

| Event | Traditional record lock (process-associated) | OFD record lock |
| --- | --- | --- |
| Open a second descriptor to same file | Same process owns locks | New description may contend |
| Duplicate the originally opened descriptor | Process remains owner | Shares original description |
| Close unrelated same-file descriptor in owning process | Process locks on file released | Not the last owner of original description |
| Close one of multiple aliases | Process locks on file released | Remaining reference keeps the description |
| Close last reference to locked OFD | Different ownership rule already applies | Lock released |

Both are advisory interfaces: cooperating programs must honor the same protocol and byte ranges. A lock cannot ensure that an arbitrary process is unable to write data. Access mode, permissions, inode ownership, namespace placement and filesystem behavior all matter separately. Do not move the lock path when promoting the data manifest. If writers each find a different inode by opening a pathname that is regularly replaced, they may obtain separate locks and mistakenly believe there is one coordinator. Use a deliberately stable approved lock object for the given workflow or other independently validated distributed coordination. A single byte can be sufficient for one coarse cooperative writer guard, but the mapping between application resource and byte range must remain stable across versions.

Qualify not just open and close, but the path through worker setup and termination. Review who duplicates the lock descriptor, how descriptors are passed into libraries, whether they are inherited across exec, and what happens when helpers are forked. Arrange close-on-exec and intentional inheritance consistent with the workflow's lifetime. Merely switching lock operations from one command constant to another will not fix an ownership leak. A lingering duplicate in a helper can keep the guard held after the writer's intended shutdown. Conversely, deliberately sharing one description among cooperating workers can be correct if there is only one authorized owner for lock release and all aliases have a bounded lifetime.

## Run a native local contention and close test

The following Python driver compiles a small C program using the local system headers and compiler. The fixture needs Linux, a compiler supporting the stated C invocation and a filesystem accepting both lock types. It creates a one-byte synthetic file under a private temporary directory. All acquisitions are nonblocking; the child tests conflict by opening its own descriptor, and explicitly closes the inherited alias in the OFD contention test. The test checks EACCES or EAGAIN as a possible contention response, not every failure as a valid blocked lock. Any other error causes failure. The script never accesses a shared path or waits for a production lock.

Save as ofd_lock.py:

```python
from pathlib import Path
import subprocess, tempfile
code = r"""
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>
static void check(int ok) {
    if (!ok) { perror("fixture"); exit(2); }
}
static int lock_byte(int fd, int cmd, short type) {
    struct flock l = {.l_type=type,.l_whence=SEEK_SET,
                      .l_start=0,.l_len=1,.l_pid=0};
    if (fcntl(fd,cmd,&l)==0) return 1;
    check(errno==EAGAIN || errno==EACCES);
    return 0;
}
static int child_try(const char *path, int cmd, int inherited) {
    pid_t pid=fork(); check(pid>=0);
    if (pid==0) {
        if (inherited>=0) check(close(inherited)==0);
        int fd=open(path,O_RDWR); check(fd>=0);
        int held=lock_byte(fd,cmd,F_WRLCK);
        check(close(fd)==0);
        _exit(held ? 0 : 1);
    }
    int status; check(waitpid(pid,&status,0)==pid);
    check(WIFEXITED(status) && WEXITSTATUS(status)<=1);
    return WEXITSTATUS(status)==0;
}
int main(int argc,char **argv) {
    check(argc==2);
    const char *path=argv[1];
    int held=open(path,O_RDWR); check(held>=0);
    int extra=open(path,O_RDWR); check(extra>=0);
    check(lock_byte(held,F_SETLK,F_WRLCK));
    check(!child_try(path,F_SETLK,-1));
    check(close(extra)==0);
    check(child_try(path,F_SETLK,-1));
    puts("process lock: unrelated same-file close released it");
    check(close(held)==0);

    held=open(path,O_RDWR); extra=open(path,O_RDWR);
    check(held>=0 && extra>=0);
    int alias=dup(held); check(alias>=0);
    check(lock_byte(held,F_OFD_SETLK,F_WRLCK));
    check(!lock_byte(extra,F_OFD_SETLK,F_WRLCK));
    check(close(extra)==0);
    check(close(held)==0);
    check(!child_try(path,F_OFD_SETLK,alias));
    check(close(alias)==0);
    check(child_try(path,F_OFD_SETLK,-1));
    puts("OFD lock: surviving duplicate retained it until final close");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    (d/"fixture.c").write_text(code)
    (d/"data").write_bytes(b"x")
    subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra",
                    str(d/"fixture.c"), "-o", str(d/"fixture")],
                   check=True, timeout=10)
    subprocess.run([str(d/"fixture"), str(d/"data")],
                   check=True, timeout=5)
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python ofd_lock.py
process lock: unrelated same-file close released it
OFD lock: surviving duplicate retained it until final close
```

The actual fixture executed with Python 3.12.16, GCC 14.2.0, glibc 2.41, Linux 6.18.64 and a tmpfs-backed private directory. A child could not acquire the parent process's traditional lock while it remained held, then acquired after the parent closed its extra independently opened descriptor. For OFD locking, an independent descriptor failed to lock while the original held the byte; after closing the original and the unrelated descriptor, the surviving duplicate still retained the lock. Once the alias was closed, the child acquired independently. These are lock-lifetime observations in an isolated local runtime. They do not demonstrate throughput, cross-host locking, remote failure recovery or an application deployment on a cluster.

## Qualify the staging ownership contract

Use a new, small candidate directory under the exact supported cluster client and export path. The following read-only inventory commands are proposed, not measured output:

```bash
uname -r
getconf GNU_LIBC_VERSION
cc --version
findmnt -T "$LOCK_TEST_DIR" -o TARGET,SOURCE,FSTYPE,OPTIONS
stat -c '%d %i %F %a' "$LOCK_TEST_FILE"
```

Never probe real active locks or modify their permissions. Installations on parallel or distributed storage must establish that the operations, lock translation, client recovery and cross-host contention semantics are supported for the deployed releases. Do not assume the local tmpfs result predicts a Lustre, BeeGFS, Spectrum Scale or NFS cluster. If the exact supported mode is unclear, stop at a vendor-documented local proof and retain the existing supported coordination policy. On the approved synthetic file run two independent test workers on different intended clients. Test disjoint bytes, overlapping ranges, conflicting readers/writers and nonblocking contention. Confirm the expected error classification under the tested lock command. A reported timeout or server interruption is not evidence that a lock has safely transferred.

Test the full application path: launch the intended writer, have a metadata helper open and close the same stable lock file, then try an independently opened descriptor in a second process. Verify the selected lock family under the actual language binding and confirm that expected overlap remains rejected. Exercise intentional worker termination, permitted child-handoff and controlled descriptor cleanup with a watchdog so a helper cannot keep a test indefinitely outstanding. Capture exact client versions, communicator/job identity, lock operation and byte range, holder lifecycle and whether exclusion survives the helper operations. Never collect live application payloads or credentials in the qualification transcripts.

Include known-answer application output as a second acceptance boundary. The guard should serialize writing and not merely return a success code. A small synthetic checkpoint generation should be written by exactly its intended owner and remain digest-correct after the monitored helper actions. No process should make progress on a conflicting write until authorized. For performance comparison use the same ownership semantics and workload, log periods spent waiting, time holding the lock and resulting complete accepted generation rate; a faster invalid protocol is a failed baseline. Test fairness and starvation separately rather than infer them from a few acquisitions.

If the staging lock remains held by an unexpected alias, stop admission of that test generation, inspect descriptor ownership using approved process-private evidence, and retire the documented owner and its helpers. Do not infer that deleting or renaming the lock file recovers coordination: it can leave the old open description live while new opens refer elsewhere. If the validation is inconclusive, restore the previously qualified protocol only after every candidate participant has quiesced and the lock namespace and generation are reconciled. Never mix old and new lock schemes opportunistically across a running writer pool. Keep checkpoint retention, publication ordering, crash durability and application restart correctness as separate evidence gates.

Related guides: [NFSv4.1 byte-range lock handoff](/writing/qualify-nfsv41-byte-range-lock-handoff/), [Deleted-open checkpoint capacity](/writing/hpc-scratch-deleted-open-checkpoint-capacity/), and [Checkpoint no-replace publication race](/writing/hpc-checkpoint-noreplace-publication-race/).
