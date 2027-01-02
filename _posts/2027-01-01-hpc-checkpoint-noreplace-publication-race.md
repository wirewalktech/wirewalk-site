---
layout: post
title: "Prevent concurrent HPC checkpoint writers from replacing an accepted generation"
seo_title: "HPC Checkpoint Publication: renameat2 No-Replace Admission"
description: "Qualify Linux RENAME_NOREPLACE as a single-winner publication primitive, test concurrent candidates and keep namespace visibility distinct from crash durability."
summary: "A native concurrent ext4 fixture verifies that exactly one writer publishes an immutable manifest and competing attempts cannot overwrite it."
date: "2027-01-01T21:31:39-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-noreplace-publication-race/
tags: [HPC, Checkpoints, Linux, Storage, Concurrency, Reliability, Filesystems]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, reliability, benchmarking]
---

A restartable HPC workflow may have two contenders for the same checkpoint generation: the original writer that was slow to finish, and a replacement initiated after a retry, scheduler requeue or coordinator timeout. If publication simply replaces a well-known filename, a late contender may silently change the accepted generation. A reader that validated an earlier manifest might then restart a different generation without an obvious I/O error.

Ordinary temporary-file rename is valuable for presenting a complete file atomically to readers, but its potential to replace an existing destination does not enforce a single immutable winner. First decide whether a generation is intentionally overwritable or requires no-replace admission, then use an appropriate storage primitive documented for that filesystem. This article addresses publication of a small immutable manifest naming an already verified generation. It is not a distributed transaction protocol for multiple changing files.

The source baseline is [Linux man-pages 6.9.1 rename(2)](https://manpages.debian.org/trixie/manpages-dev/rename.2.en.html) and [fsync(2)](https://manpages.debian.org/trixie/manpages-dev/fsync.2.en.html). A local native test was executed on Linux 6.18.64 with glibc 2.41 and ext4. It demonstrates namespace collision behavior for independent local processes. It does not establish multi-node NFS or parallel filesystem behavior, crash durability, restart correctness of actual scientific data, or transfer throughput.

## Treat generation identity as part of the protocol

A checkpoint generation should identify its expected dataset, input and application release, participating rank or component outputs, logical sizes, integrity checks and supported restart method. A publication manifest must describe immutable or otherwise protected artifacts; a no-replace rename of a manifest does not prevent another process from mutating a referenced payload or unlinking a published name. Control the namespace permissions and lifecycle rather than treating the syscall as an access-control mechanism.

For example, let candidate A and candidate B produce separate private directories for an intended job generation G. They do not share temporary filenames or write into each other's data. Once each candidate has validated their own complete data, they prepare separate finalized manifest files in the same destination filesystem as the immutable name for G. Only the contender that successfully creates the committed name owns that publication. Subsequent readers obtain the manifest and verify its generation identity and payload checks according to the application's protocol.

Avoid this unsafe check-before-action pattern: confirm the destination does not exist and then perform a separate ordinary rename. Another actor can publish between those operations. The ordinary rename operation may replace the now-existing name. The check and namespace operation need to be one supported conditional primitive.

Linux renameat2 accepts the RENAME_NOREPLACE flag, which rejects an existing destination rather than replacing it. This requires filesystem support. ext4 supports the flag since Linux 3.15; other support depends on the filesystem and version as documented. Linux returns EEXIST for an existing destination under this operation. Treat invalid-flag, unsupported-operation or cross-device errors as a failed capability test, not permission to use a silently weaker publication path.

A separate immutable-generation protocol with a mutable pointer named latest may still require a distinct monotonicity or compare-and-set mechanism for that pointer. No-replace on a generation-specific name does not prevent an older, already existing generation from later being selected as latest by a misguided coordinator.

## Run a bounded two-contender native fixture

The following C program creates two exclusive one-byte candidate files in an ordinary private directory and synchronizes their bytes. A pipe releases two forked processes to compete for a single name. It checks the process statuses, the published content, the remaining conflicting candidate and an additional late attempted publication. The test requires the directory filesystem to support RENAME_NOREPLACE and directory synchronization. It never operates on real checkpoints, block devices, or names outside the temporary directory.

Save as no-clobber.c and compile with a glibc and headers supporting renameat2. Run the fixture in approved quota-limited scratch, not on a production checkpoint namespace. The small process count and external timeout bound the test. The program does not assert that a specific process wins, as that would introduce a scheduler-dependent assumption.

```c
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

static void fail(const char *what) { perror(what); exit(2); }
static void stage(int dir, const char *name, char marker) {
    int fd = openat(dir, name, O_WRONLY|O_CREAT|O_EXCL, 0600);
    if (fd < 0) fail("stage open");
    if (write(fd, &marker, 1) != 1) fail("stage write");
    if (fdatasync(fd) || close(fd)) fail("stage synchronization");
}
static int verify(int dir, const char *name, char want) {
    int fd = openat(dir, name, O_RDONLY);
    char b[2];
    if (fd < 0) return 0;
    ssize_t n = read(fd, b, sizeof b);
    int rc = close(fd);
    return n == 1 && b[0] == want && rc == 0;
}
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int dir = open(argv[1], O_RDONLY|O_DIRECTORY);
    if (dir < 0) fail("open test directory");
    const char *staged[] = {"candidate-A", "candidate-B"};
    stage(dir, staged[0], 'A');
    stage(dir, staged[1], 'B');
    int gate[2];
    if (pipe(gate)) fail("pipe");
    pid_t children[2];
    for (int i = 0; i < 2; ++i) {
        children[i] = fork();
        if (children[i] < 0) fail("fork");
        if (!children[i]) {
            char go;
            close(gate[1]);
            if (read(gate[0], &go, 1) != 1) _exit(2);
            if (!renameat2(dir, staged[i], dir, "committed",
                           RENAME_NOREPLACE)) _exit(0);
            _exit(errno == EEXIST ? 1 : 2);
        }
    }
    close(gate[0]);
    if (write(gate[1], "go", 2) != 2) fail("gate write");
    close(gate[1]);
    int wins=0, conflicts=0, winner=-1, loser=-1;
    for (int i=0; i<2; ++i) {
        int status;
        if (waitpid(children[i], &status, 0) < 0) fail("waitpid");
        if (!WIFEXITED(status)) return 3;
        if (WEXITSTATUS(status)==0) { ++wins; winner=i; }
        else if (WEXITSTATUS(status)==1) { ++conflicts; loser=i; }
        else return 3;
    }
    if (wins!=1 || conflicts!=1 ||
        !verify(dir, "committed", (char)('A'+winner)) ||
        !verify(dir, staged[loser], (char)('A'+loser))) return 3;
    stage(dir, "late-candidate", 'C');
    int r = renameat2(dir, "late-candidate", dir, "committed",
                      RENAME_NOREPLACE);
    if (r != -1 || errno != EEXIST ||
        !verify(dir, "committed", (char)('A'+winner)) ||
        !verify(dir, "late-candidate", 'C')) return 3;
    if (fsync(dir)) fail("directory fsync");
    if (close(dir)) fail("directory close");
    printf("publish success=%d EEXIST conflicts=%d\n", wins, conflicts);
    puts("winner content and conflicting candidate verified");
    puts("late no-replace attempt rejected; winner preserved");
    return 0;
}
```

```bash
cc -std=c11 -O2 -Wall -Wextra -Werror no-clobber.c -o no-clobber
d=$(mktemp -d "$PWD/no-clobber.XXXXXXXX")
uname -r
getconf GNU_LIBC_VERSION
cc --version | head -1
findmnt -T "$d" -n -o FSTYPE
timeout 10s ./no-clobber "$d"
```

The actual January 1, 2027 local run returned:

```console
6.18.64
glibc 2.41
cc (Debian 14.2.0-19) 14.2.0
ext4
publish success=1 EEXIST conflicts=1
winner content and conflicting candidate verified
late no-replace attempt rejected; winner preserved
```

The process that won successfully installed its own distinguishable marker, the loser retained its private candidate, and a subsequent competing name could not overwrite the winner. The program synchronized the destination directory after the test; it did not simulate abrupt power loss between publication stages. A filesystem that cannot support the conditional operation or synchronization should return an explicit unqualified result. Use the approved storage-service alternative if documented, rather than doing an ordinary replace after a failed check.

The fixture uses one-byte files to keep its outcome unambiguous. In a real manifest, verify its complete content and the payload identities; a malformed or partially written candidate cannot be eligible just because it wins the naming race.

## Design recovery and failure interpretation across nodes

Namespace visibility and crash durability are separate boundaries. The Linux fsync manual notes that synchronizing a file does not itself guarantee persistence of its containing directory entry. Follow the storage provider's documented synchronization and failover semantics; do not claim that a successful local directory synchronization verifies the distributed backend or an actual power-loss case.

Certain remote filesystem failures can also be ambiguous. The rename documentation cautions that an NFS server could complete an operation before a failure, so a retransmission might be rejected even though the destination was installed earlier. Verify the destination identity and the application's idempotence policy before declaring an ambiguous failure a definite loser. Do not blindly issue a replacing rename or delete the accepted name in an attempt to retry.

| Reserved test case | Expected proof | Decision |
| --- | --- | --- |
| Two valid contenders | At most one committed manifest, correct referenced artifacts, other candidates kept isolated. | Reject competing overwrite or mutation of accepted data. |
| Existing winner and late retry | Existing generation and per-file integrity unchanged; conflict retained. | Reconcile the retry with the same generation identity rather than republishing it. |
| Invalid candidate | Independent validation prevents it from reaching publication. | Reject a winner chosen solely by completion order. |
| Controlled client/server recovery | After the provider's supported isolated failure test, identify actual installed winner, or record unresolved state. | Do not infer final state solely from an ambiguous network error. |

For parallel filesystems, start with two separate authorized client nodes using small valid synthetic datasets, and independently observe the eventual committed identity from a fresh reader. Check that the complete payload can be read and decoded by the real application. Validate a deliberately corrupted or incomplete candidate in a local test harness without publishing it. Include one supported recovery test for interruptions at a meaningful phase of the publication protocol, with the staging storage owner controlling failure injection. Do not disrupt production clients or attempt to create capacity exhaustion.

Keep the last accepted generation until the new generation has passed the real restart gate. On failure, quarantine the proposed candidate and return to the previous supported publication method; clean only expressly disposable unaccepted artifacts after reconciling their identity. Requalification follows a client library, filesystem, checkpoint writer or protocol change. A precise single-winner operation makes retries safer, but it cannot replace the application-level validity, data lifetime and recovery contract.

Primary references: [Linux man-pages 6.9.1 rename(2)](https://manpages.debian.org/trixie/manpages-dev/rename.2.en.html) and [fsync(2)](https://manpages.debian.org/trixie/manpages-dev/fsync.2.en.html), reviewed January 1, 2027.

Read next: [node-local scratch staging and result publication](/writing/slurm-node-local-scratch-staging-result-publication/), [checkpoint preallocation qualification](/writing/hpc-checkpoint-preallocation-keep-size-qualification/), [distributed checkpoint storage and restart tests](/writing/distributed-ai-checkpoint-storage-restart-testing/).

Related engineering method: [Reconcile checkpoint discovery after missed filesystem notifications](/writing/hpc-checkpoint-inotify-reconciliation-qualification/).

Related engineering method: [Qualify atomic checkpoint manifest exchange and reader generations](/writing/hpc-checkpoint-atomic-exchange-generation-qualification/).

Related engineering method: [Qualify rooted checkpoint shard resolution before accepting a manifest](/writing/hpc-checkpoint-rooted-path-resolution-qualification/).
