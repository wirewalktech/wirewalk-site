---
layout: post
title: "Qualify checkpoint preallocation without publishing an unwritten file"
seo_title: "HPC Checkpoint Preallocation: fallocate KEEP_SIZE Admission"
description: "Test Linux checkpoint preallocation separately from visible file length and integrity; budget concurrent reservations and distinguish capacity admission from publication."
summary: "A native ext4 fixture shows reserved data blocks beyond the logical end of a file, then checks header and appended records without treating allocation as completion."
date: "2027-01-01T20:36:14-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-preallocation-keep-size-qualification/
tags: [HPC, Linux, Checkpoints, Storage, Capacity, Fallocate, Filesystems]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, reliability, benchmarking, economics]
---

A parallel checkpoint campaign might write tens of large generations in the same scheduling window. Detecting capacity exhaustion after an expensive computation completes wastes compute time and can leave a failed recovery point. The Linux file allocation API provides a mechanism for obtaining space before writing it, but that reservation must not be mistaken for a complete file. A completed generation still needs the actual application state, validated content and the supported publication protocol.

This guide concerns regular-file preallocation, especially an append-oriented writer. It is distinct from preserving holes in a sparse copy, choosing direct I/O, or controlling copy-on-write allocation. The source baseline is [Linux man-pages 6.9.1 fallocate(2)](https://manpages.debian.org/trixie/manpages-dev/fallocate.2.en.html). A small local C fixture was executed on Linux 6.18.64, glibc 2.41 and ext4. It verified a reservation beyond the logical file end and a subsequent append into the reserved range. It did not test a production filesystem, actual quota enforcement, durability after component failure, parallel throughput or a scientific checkpoint.

## Separate capacity from the writer's logical protocol

A successful default Linux fallocate operation reserves space over its specified range and extends the visible file size if necessary. Existing bytes are not intentionally replaced by this allocation operation. A formerly unwritten segment of the allocated range reads as zeros within the file's logical length. Consequently, a new file at the expected final length could contain only reserved, unwritten space. It is dangerous to use file length alone as the checkpoint completion signal.

FALLOC_FL_KEEP_SIZE allows allocation beyond the logical end without increasing that visible length, using the same underlying capacity concept. The documented purpose includes preallocating for append workflows. The resulting unused space may be reflected in filesystem allocation accounting even while the file remains small. The API documentation describes the successful reservation as protection against later insufficient-disk-space failure within that range. This is a filesystem-level contract, not evidence that a distributed deployment can tolerate every storage failure, a copy-on-write transformation, exhausted metadata resources or an administrative quota change.

A supported Linux filesystem implementation must supply the relevant semantics. Do not fall back to just truncating the apparent length when an allocation call fails: file extension need not reserve blocks. Likewise, writing explicit zeros to achieve the same apparent length is an expensive separate I/O strategy, not evidence that the provider implements the requested reservation. The GNU or POSIX interfaces have their own specific flags and errors; use the operation the actual checkpoint writer will call.

| Capacity mechanism | Logical length behavior | What it cannot establish |
| --- | --- | --- |
| Conventional truncate to a larger size | Extends logical length; the gap reads as zeros. | That physical blocks or relevant quota have been reserved. |
| Default fallocate | May extend logical length and obtains space for the requested range when supported. | That application records were written, synchronized or recoverable. |
| FALLOC_FL_KEEP_SIZE | Reserves the designated range without extending logical size. | That the bytes past the current logical end exist as expected application state. |

Choose the mechanism in coordination with the file reader. Some fixed-format files need known final length early; others can use append-oriented semantics. A temporary generation and independent completion manifest are useful in either model.

## Reproduce reservation and append on a disposable regular file

The native C program creates one exclusive regular file in a private directory. It writes a 4 KiB header, reserves a 4 MiB interval with KEEP_SIZE, checks that the logical length stays unchanged, then writes an additional 4 KiB at the current end and checks both records after synchronization. The byte patterns differ deliberately. It reports measured file allocation from st_blocks in 512-byte units. It is not a quota test and does not run a capacity-exhaustion negative control. Use a quota-limited, explicitly approved staging directory with at least several MiB free and an ordinary user identity. Do not pass an actual checkpoint or device name.

Save as prealloc.c. Use headers and libc with Linux fallocate support; record any unsupported operation rather than hiding it.

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <sys/stat.h>
#include <unistd.h>
#include <inttypes.h>
#include <string.h>

static void fail(const char *s) { perror(s); exit(2); }
static struct stat snapshot(int fd, const char *label) {
    struct stat st;
    if (fstat(fd, &st)) fail("fstat");
    printf("%s: logical=%jd allocated=%jd\n", label,
           (intmax_t)st.st_size, (intmax_t)st.st_blocks * 512);
    return st;
}
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int fd = open(argv[1], O_RDWR | O_CREAT | O_EXCL, 0600);
    if (fd < 0) fail("open exclusive");
    const off_t reservation = 4 * 1024 * 1024;
    unsigned char buf[4096], readback[4096];
    memset(buf, 0x5a, sizeof buf);
    ssize_t n = pwrite(fd, buf, sizeof buf, 0);
    if (n < 0) fail("first pwrite");
    if (n != sizeof buf) return 2;
    if (fdatasync(fd)) fail("fdatasync");
    struct stat initial = snapshot(fd, "header");
    if (fallocate(fd, FALLOC_FL_KEEP_SIZE, 0, reservation))
        fail("fallocate KEEP_SIZE (unsupported or failed reservation)");
    struct stat held = snapshot(fd, "reserved");
    if (initial.st_size != sizeof buf || held.st_size != initial.st_size)
        return 3;
    n = pread(fd, readback, sizeof readback, 0);
    if (n < 0) fail("header pread");
    if (n != sizeof readback || memcmp(buf, readback, sizeof buf)) return 3;
    memset(buf, 0xa5, sizeof buf);
    n = pwrite(fd, buf, sizeof buf, sizeof buf);
    if (n < 0) fail("append pwrite");
    if (n != sizeof buf) return 2;
    if (fdatasync(fd)) fail("fdatasync");
    struct stat after = snapshot(fd, "append");
    n = pread(fd, readback, sizeof readback, sizeof buf);
    if (n < 0) fail("append pread");
    if (n != sizeof readback || memcmp(buf, readback, sizeof buf) ||
        after.st_size != 2 * sizeof buf) return 3;
    memset(buf, 0x5a, sizeof buf);
    n = pread(fd, readback, sizeof readback, 0);
    if (n < 0) fail("final header pread");
    if (n != sizeof readback || memcmp(buf, readback, sizeof buf)) return 3;
    printf("header and appended bytes verified; reservation=%jd\n",
           (intmax_t)reservation);
    if (close(fd)) fail("close");
    return 0;
}
```

```bash
cc -std=c11 -O2 -Wall -Wextra prealloc.c -o prealloc
d=$(mktemp -d "$PWD/prealloc.XXXXXXXX")
uname -r
getconf GNU_LIBC_VERSION
cc --version | head -1
findmnt -T "$d" -n -o FSTYPE
./prealloc "$d/data"
```

The actual January 1, 2027 local execution returned:

```console
6.18.64
glibc 2.41
cc (Debian 14.2.0-19) 14.2.0
ext4
header: logical=4096 allocated=4096
reserved: logical=4096 allocated=4194304
append: logical=8192 allocated=4194304
header and appended bytes verified; reservation=4194304
```

On this fixture, the reported allocation increased to 4 MiB while the visible length held at 4 KiB. The append increased the logical length to 8 KiB without increasing reported allocation. Other supported filesystems may report different allocation accounting or granularity. The program validates file length and bytes but does not require another filesystem to report these same block totals. A missing reservation capability is an explicit unqualified result, not zero capacity.

Check both the target filesystem's allocation and relevant quota accounting. The stat observation is useful for a regular file, but cannot tell you how a storage provider charges replicas, compression, backend data pools or filesystem metadata. Intentionally avoid modifying reservation or punching holes in existing files as a cleanup operation. Remove only the disposable test directory after evidence is collected.

## Model concurrent reservations conservatively

A synthetic application might submit sixteen pending checkpoints at 80 GiB projected each while the previous sixteen 80 GiB generations remain protected. If the new and previous generations are independently allocated and cannot be reclaimed before promotion, provision 2,560 GiB before any metadata reserve or storage redundancy. Do not budget using only currently published logical length: the new reservations can already consume storage space. If a cancellation leaves temporary files behind, their allocated but not yet written extents may continue to contribute to occupancy.

For every workload cohort, record maximum simultaneously open pending generation count, maximum reservation per generation, retained previous checkpoints, temporary transfer files, and provider-specific accounting. A failed or abandoned writer should relinquish its reservation using the approved generation cleanup mechanism. Avoid releasing capacity until the application has durably recorded the decision to discard the generation, where its protocol requires such a record.

Do not assume that preallocating a huge future range automatically improves throughput. Extra allocation work can move a bottleneck earlier in time; an overly conservative reservation may inflate quota pressure or exclude jobs that would have completed without it. Compare allocation delay, completed correct checkpoint time including synchronization and publication, and restored useful work under equivalently loaded staging conditions. Treat early admission failures and retries as real workload costs rather than removing them from the denominator.

## Prove that the checkpoint protocol survives reservation failure

Reserve only a documented supported range before beginning the expensive stage that depends on it. Handle unsupported-operation, insufficient-space, quota or other reservation errors explicitly; do not report the file ready on an error. A successful call does not certify successful subsequent application writes. Check short writes and synchronization errors, verify complete generation content, and use the actual restart reader before making an architecture decision.

Test an append that writes less than reserved and one that reaches the declared final region, plus a controlled cancellation or an explicitly simulated reservation rejection in the writer's isolated test harness. Do not create storage exhaustion to exercise this branch on a production filesystem. Retain previous validated generations until the supported promotion gate passes. Re-admit after a client, filesystem, provider version, quota policy or checkpoint-format change; roll back to the previous supported writer policy if the new mechanism is rejected or counterproductive.

Primary reference: [Linux man-pages 6.9.1 fallocate(2)](https://manpages.debian.org/trixie/manpages-dev/fallocate.2.en.html), reviewed January 1, 2027.

Read next: [sparse checkpoint copy and capacity acceptance](/writing/hpc-sparse-checkpoint-copy-capacity-acceptance/), [checkpoint reflink capacity qualification](/writing/hpc-checkpoint-reflink-cow-capacity-qualification/), [direct I/O alignment admission](/writing/hpc-direct-io-alignment-admission/).
