---
layout: post
title: "Audit HugeTLB reservation and NUMA capacity before admitting memory-intensive HPC jobs"
seo_title: Linux HugeTLB NUMA Reservation and Cgroup Capacity for HPC
description: Check Linux 6.12 HugeTLB pool sizes, reserved pages, NUMA placement and cgroup limits before accepting memory-intensive CPU or GPU-host workloads.
summary: A read-only capacity screen separates ordinary RAM, reserved large pages and actual job access.
date: '2027-01-01T09:27:00-05:00'
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hugetlb-numa-reservation-admission/
tags: [Linux, NUMA, HugeTLB, Memory, CPU, HPC Acceptance]
content_type: Technical guide
domain: HPC host architecture
---

A solver or accelerator-host process can fail a large-page allocation while a node still reports substantial ordinary available memory. HugeTLB pools have their own page sizes and reservations, and a job's memory placement may restrict which NUMA nodes it can use. A cluster-wide count of available gigabytes does not prove that a particular job can fault in its requested large-page working set.

This is a documentation-based admission procedure for Linux 6.12 using the kernel's [HugeTLB page guide](https://docs.kernel.org/6.12/admin-guide/mm/hugetlbpage.html), [transparent hugepage guide](https://docs.kernel.org/6.12/admin-guide/mm/transhuge.html), [cgroup v2 documentation](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html) and [/proc mapping reference](https://docs.kernel.org/6.12/filesystems/proc.html). The numerical illustration is synthetic; no physical host or cluster was exercised.

## Know which page mechanism the workload requests

Transparent hugepages and explicit HugeTLB allocations are different mechanisms. Linux may promote eligible virtual memory regions to THP; explicit HugeTLB mappings draw on pools reserved for a particular page size. A reserved HugeTLB page cannot be used as ordinary memory or swapped out like a normal anonymous page. Reserving too much can leave inadequate memory for page cache, host services, MPI processes and GPU staging buffers.

Record the exact application and runtime option that requests explicit large pages, its page size and mapping policy. A GPU's high-bandwidth device memory is outside this host-memory audit. An accelerator allocation, pinned host buffer or THP-enabled kernel does not by itself prove any HugeTLB mapping exists.

## Inventory the actual pools, not a single total

On an approved staging node, collect read-only kernel state. The following commands are a proposed procedure, not captured cluster output.

```bash
uname -r
grep -E '^(MemAvailable:|HugePages_|Hugepagesize:|Hugetlb:)' /proc/meminfo
for pool in /sys/kernel/mm/hugepages/hugepages-*; do
  [ -d "$pool" ] || continue
  printf '%s\n' "$pool"
  for field in nr_hugepages free_hugepages resv_hugepages surplus_hugepages; do
    [ -r "$pool/$field" ] &&
      printf '  %s=%s\n' "$field" "$(cat "$pool/$field")"
  done
done
for pool in /sys/devices/system/node/node[0-9]*/hugepages/hugepages-*; do
  [ -d "$pool" ] || continue
  printf '%s free=%s\n' "$pool" "$(cat "$pool/free_hugepages")"
done
```

The default-size pool fields in `/proc/meminfo` are not an inventory of every supported page size. Use the separate sysfs pools. Free counts include pages that may be committed through reservations; compare `free_hugepages` and `resv_hugepages` for the same size. A snapshot of free minus reserved is a conservative screening figure for new unreserved demand, not a guarantee, because allocations and reservations can change and surplus pages are governed separately. Per-node counters do not have a per-node reservation attribution; reservation is global and actual node selection occurs when the page is faulted.

## Separate global headroom from placement

For a modeled request of 1 GiB using 2 MiB pages:

- Requested pages: 512.
- If a synthetic global pool has 800 free and 200 reserved, the snapshot screen is 600 globally unreserved pages.
- If the job is strictly bound to a NUMA domain with only 128 free pages of that size, those global totals do not clear the locality gate.

The global pool passes a rough count screen but the local pool fails it. Do not treat a spare page on another socket as local capacity. The actual outcome can also depend on the application's mapping, reservation strategy, memory policy, cpuset, filesystem restrictions and concurrent activity. Do not try to resolve failure by relaxing production isolation.

## Read the actual job boundary

From the same approved job allocation, inspect allowed CPUs and memory nodes with:

```bash
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' /proc/self/status
cat /proc/self/cgroup
findmnt -t cgroup2 -o TARGET,ROOT
```

Resolve the cgroup path and mount root in the correct namespace using those observations; don't concatenate a host path blindly with a container-relative cgroup path. Ask the administrator to identify the job's actual cgroup directory and applicable ancestor limits. For a confirmed accessible job cgroup, inspect size-specific `hugetlb.*.current`, `hugetlb.*.max`, `hugetlb.*.events` and `hugetlb.*.numa_stat` files, when present. A hierarchical HugeTLB limit is enforced at page-fault time; the `max` event field counts failures caused by that limit. Missing files may reflect kernel configuration, delegation or namespace visibility, not unlimited access. Compare usage and all effective ancestor constraints in the same snapshot. Never write new limits from a user job.

For an owned canary process at the chosen phase, capture the following mapping fields only if permissions allow; use the actual canary PID and avoid tight polling because inspecting mappings can add overhead.

```bash
# Set PID to the approved canary process ID.
grep -E '^(KernelPageSize|MMUPageSize|AnonHugePages|Shared_Hugetlb|Private_Hugetlb|VmFlags):' "/proc/$PID/smaps"
```

The mapping counters distinguish anonymous THP backing from explicit HugeTLB backing. The kernel documents that Shared_Hugetlb and Private_Hugetlb are not included in ordinary RSS/PSS: RSS alone can understate explicit large-page backing. Do not sum shared mapping counts across processes as if each were a distinct physical page.

## Qualify the job and preserve ordinary memory

Agree on a small canary supported by the exact workload release. Use the same validated scientific input, solver tolerance, process affinity and storage path. Hold the baseline page policy and test a supported explicit large-page configuration on a reserved staging node only. Capture page pools, cgroup events, actual mapped page class, output correctness, elapsed time and host memory availability before setup, at the working-set phase, and after cleanup. Match the run boundary and include allocation failures; do not report a speedup from a partially completed canary.

A pass requires all of: the intended mapping actually backs the target region, the placement and cgroup limits allow the tested working set, output meets the scientific criteria, ordinary host memory remains above the agreed headroom and no new job-attributed HugeTLB limit failure appears. Repeat after the application release, kernel, NUMA placement or pool policy changes. A clean tiny canary does not certify future full-scale allocations.

If the candidate fails, stop the canary, release its mappings and return to the previously approved application settings. An administrator should restore any staging-only pool changes using the recorded prior configuration and verify both large-page pool and ordinary memory recovery. Do not change kernel boot parameters or resize pools on active production nodes.

Combine this screen with [NUMA first-touch placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/), [GPU NUMA admission](/writing/kubernetes-gpu-numa-admission-contract/), and [Slurm device isolation](/writing/slurm-cgroup-v2-gpu-isolation-validation/) before treating a node's installed RAM as eligible solver capacity.

Related engineering method: [Measure transparent hugepage residency in the actual HPC working set](/writing/linux-thp-mapping-residency-hpc-acceptance/).
