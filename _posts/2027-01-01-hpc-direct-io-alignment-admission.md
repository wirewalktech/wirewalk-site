---
layout: post
title: "Qualify direct-I/O alignment on HPC checkpoint files before benchmarking"
seo_title: "HPC Direct I/O Alignment: statx and O_DIRECT Acceptance"
description: "Inspect per-file Linux direct-I/O alignment, verify bounded aligned round trips and distinguish fallback from supported checkpoint I/O before benchmarking."
summary: "A native C fixture checks per-file alignment and logically valid I/O; a test matrix keeps direct-path eligibility separate from storage throughput and durability."
date: "2027-01-01T19:31:30-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-direct-io-alignment-admission/
tags: [HPC, Linux, Direct I/O, Checkpoints, Storage, NVMe, Benchmarking]
content_type: Technical guide
domain: HPC storage and recovery
reference_topics: [storage, os-kernel, benchmarking, reliability]
---

When a parallel checkpoint writer switches from a buffered API to direct I/O, three otherwise valid parts of its format may stop working: the address of a memory buffer, the length of an extent, and the file position of that extent. Simply increasing the block size in a storage benchmark may align the test while leaving the application's small header, uneven rank partitions and final partial write unqualified. A benchmark that silently executes a different path than the application cannot answer the architecture question.

The source baseline is the [statx(2) manual shipped in Linux man-pages 6.9.1](https://manpages.debian.org/trixie/manpages-dev/statx.2.en.html) and its [open(2) documentation](https://manpages.debian.org/trixie/manpages-dev/open.2.en.html). The native fixture below was run locally on Linux 6.18.64 with ext4. It observes alignment and read/write correctness on one small regular file. It does not measure a parallel filesystem, bypass of server-side caching, durability after power interruption or GPU-direct transfers.

## Query the file, not a generic block-device number

Linux added the STATX_DIOALIGN request in 6.1. When supported for the specific file, the returned memory alignment describes where a user buffer may begin, and the offset alignment describes acceptable file offsets and segment lengths. Test the returned stx_mask before interpreting the values: the requested bit is not a promise that the filesystem populated the corresponding fields. A reported pair of zero values indicates direct I/O is not supported on that file under this interface; an absent result bit is unknown, not proof of support or lack of support.

An apparently successful O_DIRECT open does not remove the need for the alignment check. The documented behavior of misaligned requests varies across filesystems: an operation can fail, or it can be handled as buffered I/O. A successful misaligned read is therefore not a path certificate. Even a correctly aligned direct read does not establish that a distributed filesystem bypassed every cache in its storage system. Qualification must preserve the storage application's own counters or supported observability when judging the backend path.

| Request component | Why it becomes misaligned | Evidence needed |
| --- | --- | --- |
| User buffer address | A header is prepended to an aligned allocation, or a subview starts partway into a buffer. | The actual address of every submitted memory segment, not just the base allocation. |
| File offset | Variable-length rank records start after the preceding record. | Record offsets and their alignment for each writer, including restarts. |
| Request length | The last write in a chunk is shorter than the regular transfer size. | Length of the tail request and correctness of any supported padding or secondary path. |
| File or mount | A job lands on another storage tier, or changes the actual path used after restaging. | Alignment response from files in the real destination cohort and the actual client software versions. |

Architects should specify the permissible fallback independently from the alignment decision. For a buffered fallback, measure and budget its cost separately; for a strict-direct requirement, a path that cannot establish compliance must be rejected or marked unverified.

## Create a bounded native fixture

Use a private, quota-limited test directory on the mounting configuration being qualified. Run as an unprivileged user. The C fixture creates a new regular file exclusively, never a pre-existing file or a block device, and performs one bounded synchronous transaction. Build against Linux headers and a libc exposing statx and STATX_DIOALIGN; on older development environments, obtain a supported toolchain or record the capability test as unsupported. Do not substitute a guessed value. Save the following as direct-align.c.


```c
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int fd = open(argv[1], O_CREAT | O_EXCL | O_RDWR | O_DIRECT, 0600);
    if (fd < 0) { perror("exclusive O_DIRECT open"); return 2; }
    struct statx sx = {0};
    if (statx(fd, "", AT_EMPTY_PATH, STATX_DIOALIGN, &sx) < 0) {
        perror("statx"); return 2;
    }
    if (!(sx.stx_mask & STATX_DIOALIGN)) {
        puts("alignment not reported; inconclusive"); return 2;
    }
    size_t mem = sx.stx_dio_mem_align, off = sx.stx_dio_offset_align;
    printf("DIO alignment: memory=%zu offset/length=%zu bytes\n", mem, off);
    if (!mem || !off || mem > 65536 || off > 65536 ||
        (mem & (mem - 1)) || (off & (off - 1))) return 2;
    size_t alloc = mem > sizeof(void *) ? mem : sizeof(void *);
    size_t n = off > 4096 ? off : 4096;
    unsigned char *buf = NULL;
    if (posix_memalign((void **)&buf, alloc, n) != 0) return 2;
    for (size_t i = 0; i < n; ++i) buf[i] = (unsigned char)(i % 251);
    ssize_t w = pwrite(fd, buf, n, 0);
    if (w < 0) { perror("aligned write"); return 2; }
    if (w != (ssize_t)n) { fprintf(stderr, "short write: %zd\n", w); return 2; }
    if (fdatasync(fd)) { perror("fdatasync"); return 2; }
    memset(buf, 0, n);
    ssize_t r = pread(fd, buf, n, 0);
    if (r < 0) { perror("aligned read"); return 2; }
    if (r != (ssize_t)n) { fprintf(stderr, "short read: %zd\n", r); return 2; }
    for (size_t i = 0; i < n; ++i)
        if (buf[i] != (unsigned char)(i % 251)) return 3;
    printf("aligned round trip verified bytes=%zu\n", n);
    if (off > 1) {
        errno = 0;
        ssize_t bad = pread(fd, buf, n, 1);
        if (bad < 0) printf("unaligned offset read: errno=%d (%s)\n", errno, strerror(errno));
        else printf("unaligned offset read accepted: %zd bytes (path not inferred)\n", bad);
    }
    free(buf);
    if (close(fd)) return 2;
    return 0;
}
```

The fixture constrains alignments to powers of two up to 64 KiB, which is sufficient for this test, not a Linux API guarantee. A different reported constraint requires adapting the test and recording that explicitly. It uses a deterministic byte sequence to distinguish an actual successful round trip from a command that merely exits without an error. Its deliberately unaligned read does not modify the file.

Compile and run in an authorized private directory. The temporary directory holds only the disposable fixture file.

```bash
cc -O2 -Wall -Wextra -std=c11 direct-align.c -o direct-align
work=$(mktemp -d "$PWD/dio.XXXXXXXX")
uname -r
getconf GNU_LIBC_VERSION
cc --version | head -1
findmnt -T "$work" -o FSTYPE -n
./direct-align "$work/data.bin"
```

The actual January 1, 2027 local run returned:

```console
6.18.64
glibc 2.41
cc (Debian 14.2.0-19) 14.2.0
ext4
DIO alignment: memory=512 offset/length=4096 bytes
aligned round trip verified bytes=4096
unaligned offset read: errno=22 (Invalid argument)
```

This result means the queried regular file had different memory and offset/length alignment requirements. The aligned data was read back correctly, and the offset-one request was rejected. Another filesystem may report different alignments, an absent capability bit, or a successful unaligned operation. None of those outcomes licenses silently changing the test's declared I/O policy.

This fixture does not test process forking. Linux documents risks for O_DIRECT using private memory mappings when I/O and fork overlap; a runtime that creates worker processes needs its own sequencing and buffer-lifetime review. It also does not mix active buffered and direct writers on the same range. Use isolated files and supported synchronization rather than treating the API modes as interchangeable.

## Qualify the real checkpoint structure

For a representative application, enumerate its actual header, metadata, per-rank arrays, padding strategy, and final partial region. Review the documented file-format boundary: inserting padding is only valid if the reader knows how to interpret it, and writing a rounded region without correctly truncating or preserving the logical format can break portability. Do not pad or truncate files that another process is concurrently publishing.

Construct a known-answer checkpoint on the small staging allocation. Validate its logical length and checksum, then read it with the real restart reader, using the same version and decomposition expected at scale. Repeat with at least one uneven partition, one zero-length local contribution if the format supports it, one tail smaller than the direct alignment, and the smallest practical header. If the direct writer refuses the header, classify that as a writer limitation rather than a tuning result. Any buffered control must be explicitly named and separated in the record.

For each supported I/O mode, compare matched application-level completion windows rather than treating the number of successful I/O operations as useful work. Include synchronization and publication in the timed interval when the production workflow requires them. Separate full-file restart time and first scientifically valid step. Retain errors and retries: discarding a rank with a partial write can make the median falsely attractive.

## Establish the acceptance gate

Reject an architecture whose actual checkpoint cannot be produced and consumed under the proposed mode. Require the alignment query or an authoritative provider-specific capability record for every target cohort; a missing alignment feature is not itself an error but may prevent strict admission. Require the chosen test to demonstrate the intended data path using independently supported instrumentation before claiming a direct-path throughput benefit. Treat a successful fsync or fdatasync as a documented synchronization boundary, not a tested crash guarantee.

Run after a client-kernel, filesystem-driver, provider library or key checkpoint-layout change. Roll back to the earlier supported application I/O profile and re-run the reference restart if the new path fails. Retain diagnostics and delete only the private fixture directory after review. This is cheaper than tuning aggregate bandwidth around a file format that cannot be written safely.

Primary references: [man-pages 6.9.1 statx](https://manpages.debian.org/trixie/manpages-dev/statx.2.en.html) and [open](https://manpages.debian.org/trixie/manpages-dev/open.2.en.html), reviewed January 1, 2027.

Read next: [fio file verification and synchronization boundary](/writing/fio-file-verification-sync-boundary/), [GPUDirect Storage path validation](/writing/gpudirect-storage-direct-path-validation/), [checkpoint reflink capacity qualification](/writing/hpc-checkpoint-reflink-cow-capacity-qualification/).
