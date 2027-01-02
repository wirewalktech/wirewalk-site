---
layout: post
title: "Qualify relative and static NUMA memory policies across HPC allocations"
seo_title: "Linux NUMA Memory Policy: Relative Nodemasks, Static Nodes and Cpuset"
description: "Distinguish physical node selection from allocation-relative policy remapping, fault-time page residency and cpuset-limited placement in HPC host workflows."
summary: "A deterministic nodemask model and a private VMA placement probe qualify portable node selection without editing scheduler cpusets."
date: "2027-01-01T23:31:36-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/linux-numa-relative-static-memory-policy-qualification/
tags: [Linux, NUMA, CPU, Memory, Scheduling, Benchmarking]
content_type: Technical guide
domain: Cluster architecture and operating systems
reference_topics: [hardware, os-kernel, parallel-programming, benchmarking, reliability]
---

A cluster administrator may build a solver wrapper that consistently uses the first and third available memory domains. On an unrestricted test node the policy appears equivalent to physical NUMA nodes zero and two. On a shared node, however, the scheduler can grant a different set of memory domains. Passing the numbers zero and two as physical nodes may select unintended hardware or fail altogether. Binding CPU threads does not settle this question: memory policy, permitted node set, and actual page residence are different observations. This guide examines Linux NUMA policy flags and a way to reject accidental selection of a physical node number where the intended contract is allocation-relative.

The primary technical reference is [Linux 6.12 NUMA memory policy](https://www.kernel.org/doc/html/v6.12/admin-guide/mm/numa_memory_policy.html), especially policy scope, flags and cpuset interaction. The syscall interfaces are documented in [mbind(2)](https://man7.org/linux/man-pages/man2/mbind.2.html), [get_mempolicy(2)](https://man7.org/linux/man-pages/man2/get_mempolicy.2.html), [move_pages(2)](https://man7.org/linux/man-pages/man2/move_pages.2.html) and the [libnuma interface](https://man7.org/linux/man-pages/man3/numa.3.html). This is a Linux kernel/NUMA ABI method, not a portable instruction set feature. The local Python flag model below was executed. The libnuma staging probe is a proposed isolated test, not observed placement or performance measured on multiple NUMA domains.

## Select the contract before choosing masks

The physical node numbers on a machine are identifiers, not a density or locality claim. Domain numbers may be nonconsecutive. On a computing platform containing several memory tiers or accelerator-adjacent host domains, an increasing logical number need not imply any particular distance, bandwidth, socket or memory type. The portable concept here is an index into the actual set of allowed memory nodes, not a topology discovery algorithm. Use a separately verified CPU-to-memory and GPU/NIC distance inventory to decide whether that selection even matches the workload's goals.

Linux 6.12 documents two optional flags for applicable NUMA modes. With `MPOL_F_STATIC_NODES`, the application asks the kernel not to remap its physical nodemask after the allowed memory-node set changes. At rebinding, if allowed nodes overlap the original mask, policy applies to their intersection. If they become disjoint, the kernel uses the default policy. This fallback on rebinding is distinct from installing an initially invalid physical policy: a non-relative policy with no valid nodes in its intersection at installation is invalid. Do not confuse that installation rejection with the later fallback. An application requiring particular physical memory domains must reject configurations that cannot satisfy the contract; the kernel's default fallback is not necessarily operationally acceptable.

With `MPOL_F_RELATIVE_NODES`, the application supplies a mask of ordinal positions in the task or VMA's allowed memory-node set. The kernel preserves the original relative mask and reinterprets it as the allowed set changes. If a position exceeds the new allowed set, the documented remap wraps it and collapses repeated selected nodes. For example, positions zero and two in an allowed set containing [1,3,5] select physical nodes 1 and 5. If later allowed nodes are [2,4], positions zero and two both map to physical node 2. That may be perfectly legal kernel behavior but no longer provides two distinct memory domains. The policy must have an acceptance gate for that reduction in effective width. Neither flag can be combined with the other, and neither can be applied to a preferred local policy created using an empty nodemask.

Without either flag, the documentation describes remapping preferred, bind or interleave policies during a change of allowed nodes but cautions that successive rebinds might not preserve the relative intent. If the requirement is specifically physical or ordinal, express it explicitly rather than relying on default rebind behavior. Retain the original request, allowed set, effective policy readback and page allocation report; a physical mask alone cannot reconstruct the original intent.

## Test ordinal folding as a decision rule

This executable model calculates the documented relative mapping and static rebinding intersection for an interleave-style mask. It neither implements Linux memory allocation nor predicts placement after page migration or pressure. Save as `numa_policy.py`.

```python
def relative(mask, allowed):
    if not allowed or not mask or any(n < 0 for n in mask):
        raise ValueError("invalid mask")
    a = sorted(set(allowed))
    return sorted({a[n % len(a)] for n in mask})

def static(mask, allowed):
    a = sorted(set(mask) & set(allowed))
    return a if a else "default"

for allowed in ([1,3,5], [2,4], [6,8,9]):
    print(f"allowed={allowed} relative={relative([0,2],allowed)} static={static([1,5],allowed)}")
assert relative([0,2],[1,3,5]) == [1,5]
assert relative([0,2],[2,4]) == [2]
assert relative([0,2],[6,8,9]) == [6,9]
assert static([1,5],[2,4]) == "default"
```

Executed locally January 1, 2027 (ET):

```console
$ python numa_policy.py
allowed=[1, 3, 5] relative=[1, 5] static=[1, 5]
allowed=[2, 4] relative=[2] static=default
allowed=[6, 8, 9] relative=[6, 9] static=default
```

Notice how both policies agree initially. The smaller set causes the relative mask to fold to one selected domain while the static mask becomes disjoint and conceptually falls to default behavior after a rebind. These are separate operational outcomes. If the admission criterion requires a minimum of two distinct permitted domains, neither outcome establishes that contract. The third line shows a restored width on different physical nodes for relative selection. For an actual solver with a strict near-GPU physical domain requirement, the relative policy may not be the right solution at all.

This model uses sorted node identifiers to represent mask bit order and performs modular arithmetic for the relative index. It does not model unflagged Linux remapping or kernel allocation preferences. Compare this planning result against actual permitted node sets on each worker, and do not use a hypothetical policy remap as evidence of pages migrated in a running job.

## Observe an allowed set and choose a private VMA

Run the staging fixture only in an owned batch allocation on a NUMA-enabled Linux host with enough allowed memory and libnuma development headers. No privileged host changes are needed if the job permits the memory-policy syscalls. Capture the kernel build, actual hardware topology, current process CPU and memory masks and loaded runtime version; do not assume that any host-wide command reflects the job's effective allocation. Useful read-only checks from inside the job are:

```bash
uname -r
numactl --hardware
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' /proc/self/status
findmnt -t cgroup2 -o TARGET,ROOT,OPTIONS
```

The first command records version and the second reports topology as visible to the software, while the last two identify process and cgroup namespace context. A scheduler may have granted fewer resources than the hardware inventory contains. Ask the administrator to confirm any namespace-relative cgroup mapping rather than writing to guessed cgroup paths. The fixture obtains its actual allowed memory set from the libnuma interface and uses a new anonymous private mapping per case. It sets VMA policy using `mbind` with no migration flags, touches each mapped page only after policy installation, then queries residency using `move_pages` with a null destination array. That form queries pages rather than migrating them. Any syscall denial or negative per-page status is an evidence gap or failure, not proof of physical node zero.

The program compares a physical mask of the first and last currently allowed nodes against a relative mask selecting ordinal positions zero and last. They should select the same allowed physical endpoints for this initial set. It validates membership on readback, not exact per-node distribution. A one-domain allocation can exercise policy installation with a separate single-domain fixture, but cannot qualify striping across several nodes. The supplied program deliberately rejects fewer than two allowed nodes. Save as `vma_policy.c`.

```c
#define _GNU_SOURCE
#include <numa.h>
#include <numaif.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>
#include <errno.h>

static int probe(int flag, struct bitmask *mask, unsigned first,
                 unsigned last, const char *name) {
    const size_t n=128;
    long page=sysconf(_SC_PAGESIZE);
    if(page<=0) return 2;
    size_t len=n*(size_t)page;
    void *addr=mmap(NULL,len,PROT_READ|PROT_WRITE,
                    MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(addr==MAP_FAILED) {perror("mmap");return 2;}
    #ifdef MADV_NOHUGEPAGE
    if(madvise(addr,len,MADV_NOHUGEPAGE)!=0) {
        perror("madvise"); munmap(addr,len); return 2;
    }
    #endif
    if(mbind(addr,len,MPOL_INTERLEAVE|flag,mask->maskp,mask->size,0)!=0) {
        perror("mbind");munmap(addr,len);return 2;
    }
    void *pages[n];
    int status[n];
    for(size_t i=0;i<n;i++) {
        volatile unsigned char *p=(unsigned char*)addr+i*page;
        *p=(unsigned char)(i+1);
        pages[i]=(void*)p;
        status[i]=-1;
    }
    long rc=move_pages(0,n,pages,NULL,status,0);
    if(rc<0) {perror("move_pages query");munmap(addr,len);return 2;}
    if(rc!=0) {fprintf(stderr,"nonzero query status\n");munmap(addr,len);return 2;}
    unsigned count_first=0,count_last=0,bad=0;
    for(size_t i=0;i<n;i++) {
        if(status[i]==(int)first) count_first++;
        else if(status[i]==(int)last) count_last++;
        else { fprintf(stderr,"page %zu status %d\n",i,status[i]); bad++; }
    }
    printf("%s selected=%u,%u pages=%u,%u unexpected=%u\n",
           name,first,last,count_first,count_last,bad);
    munmap(addr,len);
    return bad ? 1 : 0;
}
int main(void) {
    if(numa_available()<0) return 2;
    struct bitmask *allowed=numa_get_mems_allowed();
    struct bitmask *r=numa_allocate_nodemask();
    struct bitmask *s=numa_allocate_nodemask();
    if(!allowed || !r || !s) return 2;
    unsigned first=0,last=0,k=0;
    for(unsigned i=0;i<allowed->size;i++)
        if(numa_bitmask_isbitset(allowed,i)) {
            if(!k) first=i;
            last=i; k++;
        }
    if(k<2 || k>r->size || last>=s->size) {
        fprintf(stderr,"need at least two representable allowed nodes\n");
        return 2;
    }
    numa_bitmask_clearall(r);
    numa_bitmask_setbit(r,0);
    numa_bitmask_setbit(r,k-1);
    numa_bitmask_clearall(s);
    numa_bitmask_setbit(s,first);
    numa_bitmask_setbit(s,last);
    int a=probe(MPOL_F_RELATIVE_NODES,r,first,last,"relative");
    int b=probe(MPOL_F_STATIC_NODES,s,first,last,"static");
    numa_bitmask_free(allowed);numa_bitmask_free(r);numa_bitmask_free(s);
    return a>b?a:b;
}
```

```bash
cc -std=c11 -O2 -Wall vma_policy.c -lnuma -o vma_policy
timeout 30s ./vma_policy
```

Expected known-answer criterion, not hardware output: both cases map only to the selected endpoints and report zero unexpected page statuses; record both reported per-node counts. The code deliberately guards single-domain or unrepresentable masks instead of silently using the unrestricted host. It requests small pages using `MADV_NOHUGEPAGE` on the private mapping where available; failure stops the test. It does not validate subsequent automatic NUMA migration, exact interleave ratio under allocation pressure, or shared file-backed memory. Inspect status and permissions if `move_pages` is blocked by the site's seccomp or kernel restrictions; do not weaken those restrictions. Test multiple allocation shapes using freshly granted job steps, not changes to `cpuset.mems` while real jobs run. Testing separately granted sets demonstrates policy installation under those sets, but not actual live rebind behavior.

## Make the NUMA gate operational

For a host solver or GPU feeding process, compare the planned memory-domain width with job-admission policy. If relative folding collapses a desired two-domain stripe into one, do not estimate doubled memory bandwidth from the requested two bits. If a physical requirement cannot be installed for a worker, ask for placement consistent with the required physical node rather than overriding the scheduler. A worker using a shared memory segment may require a separate shared policy; the Linux documentation warns that shared memory between disjoint cpuset node sets constrains shared policy choice. This test is intentionally private anonymous memory and cannot establish shared-memory behavior.

To verify placement in a real scientific kernel, set policy before allocating and faulting private arrays, confirm actual residency after initialization and after the measured phase, and retain separate checksum or scientific error criteria. VMA policy normally governs allocation of newly faulted pages, not automatically migration of previously resident pages; changing policy mid-solver is not proof the old arrays moved. Measure validated iteration throughput, initialization time and cross-domain counters only with the actual allocation and affinity configuration recorded. A matching membership result is a correctness precondition, not a measured performance win.

If admission fails, exit the test process, which discards the private mappings, and use the scheduler's standard resource request or a known-good local policy in a new allocation. Do not write global balancing, cpuset or huge-page settings to force a benchmark pass. Require policy installation, effective-node agreement, sufficient distinct-node width for the intended computation, valid scientific output and a useful operational metric before choosing a new host memory policy.

## Related engineering guides

- [Linux cgroup v2 effective cpuset qualification](/writing/hpc-cgroup-cpuset-effective-placement-acceptance/)
- [HPC solver NUMA first-touch memory placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/)
- [HugeTLB NUMA reservation admission](/writing/hugetlb-numa-reservation-admission/)
