---
layout: post
title: "Measure transparent hugepage residency in the actual HPC working set"
seo_title: "Linux Transparent Hugepages: Mapping Residency and Fault Costs for HPC"
description: "Separate THP policy, mapping eligibility, actual resident PMD backing and allocation fault costs using private anonymous mappings and smaps evidence."
summary: "Qualify transparent hugepages by memory-region behavior instead of assuming a host policy or explicit HugeTLB reservation describes the solver heap."
date: "2027-01-01T20:36:14-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/linux-thp-mapping-residency-hpc-acceptance/
tags: [Linux, Transparent Hugepages, NUMA, Virtual Memory, HPC, Benchmarking]
content_type: Technical guide
domain: HPC host architecture
reference_topics: [hardware, os-kernel, benchmarking, reliability, architecture-procurement]
---

Large contiguous memory regions in dense solvers, CPU-side AI preprocessing, and host staging can place pressure on address-translation structures. A transparent hugepage (THP) policy may reduce the frequency of address translation misses, but a policy saying large pages are enabled is not a finding that the application's relevant mappings actually use them. Fault handling, page alignment, fragmentation, memory placement, nonsustained residency and the shape of the allocation can all affect the outcome. Conversely, increasing backing size for sparsely accessed data can consume more memory without improving accepted work.

This method uses the Linux 6.12 [transparent hugepage documentation](https://docs.kernel.org/6.12/admin-guide/mm/transhuge.html) and [/proc mapping documentation](https://docs.kernel.org/6.12/filesystems/proc.html). It targets private anonymous CPU virtual memory, not explicit HugeTLB reservations, page-locked CUDA host allocations, file mappings, shared memory, or GPU device memory. Those paths may be governed by different rules. The local probe was compiled and executed in an isolated 6.18.64 environment, with missing THP sysfs policy access explicitly recorded; the release-specific procedure for a full host should use the actual deployed kernel and configuration. No solver benchmark, TLB speedup or production measurement is inferred.

## Four different facts to capture

First there is the host policy: the kernel's enabled modes for each supported THP size and the defragmentation mode. Linux 6.12 supports different enabled policies per size for anonymous memory. Read those values and the PMD-mappable page size from the actual host where the process will run. Then record the policy or hint applied by the allocator to each mapping. An application can request `MADV_HUGEPAGE` or `MADV_NOHUGEPAGE` for appropriate private anonymous regions. This is distinct from allocating pages with `MAP_HUGETLB`. Do not change host policy from a job script.

Next there is mapping eligibility. The per-VMA `THPeligible` field in smaps is a snapshot indicator, not the amount of THP currently backing that VMA. For actual PMD-size anonymous THP accounting, examine the per-mapping `AnonHugePages` field. The Linux documentation notes that this historically named field represents traditional PMD-sized anonymous THP, and not every multi-size THP allocation is represented there. A zero value is not proof of universally base-page-only backing on systems with other THP sizes implemented. It is specifically a zero recorded value for this field at that instant. Preserve other available metrics without generalizing beyond their documented semantics.

Finally there is observed useful work: time to initialize and fault the memory, steady-state progress, peak resident memory and the result of the task's numerical validation. A low translation-miss count on a microbenchmark that ignores reclaim, page allocation and initialization is not a useful capacity claim.

On an approved staging node, record read-only state using the following procedure. Some kernels or restricted containers expose only a subset of the tree. Treat missing reads as an access or capability limitation, not as a measured zero.

```bash
uname -r
root=/sys/kernel/mm/transparent_hugepage
for field in "$root"/enabled "$root"/defrag "$root"/hpage_pmd_size \
    "$root"/hugepages-*kB/enabled; do
    if [ -r "$field" ]; then
        printf '%s: ' "$field"; cat "$field"
    fi
done
grep -E '^(AnonHugePages|ShmemHugePages|ShmemPmdMapped|FileHugePages|FilePmdMapped):' /proc/meminfo
```

Global counters are context, not attribution. The node may host other processes changing those values. A job allocator must also preserve its declared NUMA policy and actual initial page placement: a larger backing region does not make distant memory local.

## Exercise an isolated mapping

This fixture creates a guarded reservation in its own process and changes protection only on one interior region. That creates a dedicated accessible VMA with aligned boundaries, keeping neighboring mappings out of its accounting. It writes one byte in every base-page-sized interval, reads them back for an exact checksum, and reads its own smaps. Two mappings are tested sequentially, not as a large allocation pressure experiment. In the standard mode, the PMD size comes from the kernel. The optional alignment-only mode uses a fixed 2 MiB alignment, **not** a verification of the host's PMD geometry, and is useful when the restricted environment does not expose the sysfs size. A single test is limited to at most 8 MiB of touched payload; the remaining virtual reservation remains inaccessible.

```c
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

static void fail(const char *s) { perror(s); exit(2); }
static void probe(size_t pmd, size_t page, int advice, const char *label) {
    size_t bytes=2*pmd, whole=bytes+pmd+2*page;
    char *base=mmap(NULL,whole,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if (base==MAP_FAILED) fail("mmap");
    uintptr_t a=((uintptr_t)base+page+pmd-1)/pmd*pmd;
    char *buf=(char*)a;
    if(mprotect(buf,bytes,PROT_READ|PROT_WRITE)) fail("mprotect");
    if(madvise(buf,bytes,advice)) fail("madvise");
    volatile unsigned char *v=(volatile unsigned char *)buf;
    for(size_t i=0;i<bytes;i+=page) v[i]=42;
    unsigned long long sum=0;
    for(size_t i=0;i<bytes;i+=page) sum+=v[i];
    if(sum!=42ULL*(bytes/page)) { fputs("checksum failed\n",stderr);exit(3);}
    FILE *f=fopen("/proc/self/smaps","r"); if(!f) fail("smaps");
    char line[512]; unsigned long start,end;
    int active=0,found=0,rss=-1,anon=-1,eligible=-1;
    while(fgets(line,sizeof(line),f)) {
        if(sscanf(line,"%lx-%lx",&start,&end)==2) {
            if(active) break;
            active=(start==a && end==a+bytes);
            found |= active; continue;
        }
        if(active) {
            if(sscanf(line,"Rss: %d kB",&rss)==1) continue;
            if(sscanf(line,"AnonHugePages: %d kB",&anon)==1) continue;
            if(sscanf(line,"THPeligible: %d",&eligible)==1) continue;
        }
    }
    fclose(f);
    if(!found || anon<0 || rss<0) { fputs("mapping evidence unavailable\n",stderr);exit(4);}
    printf("%s: mapping=%zu KiB Rss=%d KiB AnonHugePages=%d KiB THPeligible=%d checksum=%llu\n",
           label,bytes/1024,rss,anon,eligible,sum);
    if(munmap(base,whole)) fail("munmap");
}
int main(int argc,char **argv) {
    long page=sysconf(_SC_PAGESIZE); size_t pmd=0;
    if(argc==2 && !strcmp(argv[1],"--alignment-fixture")) {
        pmd=2*1024*1024;
        puts("fixture alignment only; PMD size not verified");
    } else {
        if(argc!=1) return 2;
        FILE *f=fopen("/sys/kernel/mm/transparent_hugepage/hpage_pmd_size","r");
        if(!f) fail("hpage_pmd_size");
        if(fscanf(f,"%zu",&pmd)!=1) { fputs("bad PMD size\n",stderr); return 2;}
        fclose(f);
    }
    if(page<=0 || pmd<(size_t)page || pmd>4*1024*1024 || pmd%(size_t)page)
        {fputs("size outside fixture scope\n",stderr);return 2;}
    printf("base=%ld bytes probe alignment=%zu bytes\n",page,pmd);
    probe(pmd,(size_t)page,MADV_NOHUGEPAGE,"NOHUGEPAGE");
    probe(pmd,(size_t)page,MADV_HUGEPAGE,"HUGEPAGE");
    return 0;
}
```

Build and run in a private staging process. Do not apply the hints to a live application or request any system-wide tuning. The probe fails if the mapping accounting is unavailable or its checksum is incorrect. The fixture does not require a particular `AnonHugePages` value; that value is the observation, not a predetermined pass.

The full mode could not run in the local restricted environment: the THP sysfs directory was not exposed. The alignment-only path then successfully measured two private mappings via smaps. The distinct accounting values are observations for this run. They do not establish a policy, exact architecture page-size configuration unavailable through sysfs, or what a production solver will observe.

Executed locally January 1, 2027 (ET):

```console
$ uname -rm
6.18.64 x86_64
$ gcc --version | head -1
gcc (Debian 14.2.0-19) 14.2.0
$ gcc -O2 -Wall -Wextra -Werror thp_probe.c -o thp_probe
$ ./thp_probe
hpage_pmd_size: No such file or directory
exit=2
$ ./thp_probe --alignment-fixture
fixture alignment only; PMD size not verified
base=4096 bytes probe alignment=2097152 bytes
NOHUGEPAGE: mapping=4096 KiB Rss=4096 KiB AnonHugePages=0 KiB THPeligible=0 checksum=43008
HUGEPAGE: mapping=4096 KiB Rss=4096 KiB AnonHugePages=4096 KiB THPeligible=1 checksum=43008
exit=0
```

This exercise does not trigger `MADV_COLLAPSE` or attempt to induce reclaim. Its positive observation includes both checksum and field readback; it is not proof of a physical TLB event rate. A mapping that shows `THPeligible=1` may have a different realized allocation after memory pressure, background collapse or splitting. Snapshot both startup and steady workload states. The readback should be associated with the intended mapping address and interval, not the first hugepage field reported for the process.

## Test the real application's memory and phase contract

Choose a validated representative input and identify the major solver arrays or model-serving host buffers that drive the working set. In an instrumented staging build, retain mapping boundaries and allocator policy for those regions. For a managed allocator with mixed uses, map the application's allocation identity to the VMA ranges before claiming the observed backing belongs to that object. Avoid exposing private process addresses in public reports. Sample self or authorized job smaps at selected boundaries; frequent full-map sampling can be intrusive.

Compare identical data and algorithms with the allocator's supported default and candidate region policy in separate fresh processes. Keep CPU bindings, memory placement, scheduler allocation, node, thread count, compiler, input, allocation sizes, precision, initialization and result validation fixed. If the allocator cannot isolate region policies, a different isolated node policy may be tested only through a coordinated administrator-approved staging plan, not random writes to sysfs.

Separate allocation and page fault/init time from warm computation, and preserve the full elapsed time to correct output as well. For diagnostics, use only hardware performance events supported by that processor/kernel and available to the job. A portable event name or count may not have equivalent semantics across CPU families. Report event scope, multiplexing where applicable, memory-region footprint, fault counts and time, NUMA placement, and completed work. A favorable TLB metric does not offset a stall-heavy allocation or memory pressure elsewhere in the job. Include a sparse-touch or variable request-size case if those exist in the actual workload: their allocation cost can look very different from this densely touched local fixture.

For multi-rank jobs, aggregate meaningful time-to-completion and per-rank peaks rather than extrapolating from one rank's warm state. If a process sees insufficient memory for its required cohort, reduce its requested concurrency or choose an admitted existing policy; do not invoke host-wide cache drops, compaction, or THP policy changes as a workaround from an application process.

Promote THP tuning only when correctness, NUMA memory placement, initialization and warm progress, memory capacity, and tail behavior all fit the declared operational envelope. Restore the known-good allocator hints or launch configuration in a replacement test process on failure. Leave host policy unchanged without separate administrator approval. Explicit HugeTLB capacity requires a different admission test.

See also [HugeTLB pool and NUMA reservation](/writing/hugetlb-numa-reservation-admission/), [solver first-touch locality](/writing/test-hpc-solver-numa-first-touch-memory-placement/) and [CPU effective cpuset placement](/writing/hpc-cgroup-cpuset-effective-placement-acceptance/).
