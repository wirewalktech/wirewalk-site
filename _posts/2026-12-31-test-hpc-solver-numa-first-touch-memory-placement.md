---
layout: post
title: "Test NUMA first-touch memory placement for CPU solvers"
seo_title: "HPC NUMA Tuning: First-Touch Memory and OpenMP Solver Tests"
description: "Compare serial and parallel initialization, verify NUMA page and thread placement, and validate solver correctness before tuning CPU memory locality."
summary: "Separate thread affinity from physical page placement and use a bounded OpenMP fixture before evaluating a real solver's memory locality."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/test-hpc-solver-numa-first-touch-memory-placement/
tags: [NUMA, CPU, OpenMP, Linux, HPC, Benchmarking]
content_type: How-to
domain: HPC application performance
application: NUMA memory locality
app_family: architecture-optimization
---

A sparse solver or memory-bound stencil can run on the expected CPU cores and still spend much of its time fetching pages from another NUMA domain. Thread placement and memory placement are separate conditions. On Linux, the default allocation policy generally favors the node on which the allocating thread runs, subject to constraints and policy. A parallel computation that follows serial initialization can therefore experience a different memory layout from one in which the workers initialize their local pieces. Automatic NUMA balancing, explicit application policies, transparent huge pages and shared mappings can complicate the result.

This guide uses Linux's [NUMA memory-policy documentation](https://www.kernel.org/doc/html/latest/admin-guide/mm/numa_memory_policy.html) and the published [numactl](https://man7.org/linux/man-pages/man8/numactl.8.html) and [numastat](https://man7.org/linux/man-pages/man8/numastat.8.html) interfaces. The small downloadable fixture was compiled and run locally to verify the two initialization paths and checksum. No physical cluster's performance or solver speedup was measured.

## Establish what the allocation permits

Inside a test allocation, record the CPU and memory-node masks, physical topology and memory available on each permitted node. A NUMA node is an operating-system memory domain and need not correspond exactly to one physical socket. Place tests within an allocation with explicit permission to use the selected CPUs and node memory.

```bash
lscpu -e=CPU,CORE,SOCKET,NODE
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' /proc/self/status
numactl --hardware
numactl --show
```

The masks constrain what is usable. Do not choose CPUs or memory nodes outside them; the kernel's cpuset restrictions take precedence over NUMA policies. Do not change global balancing, BIOS or huge-page settings to tune one job. Record such settings as part of the test environment. A single-domain allocation can validate semantics but cannot compare local and remote NUMA placement.

## Use a controlled first-touch fixture

Download [numa-first-touch.c](/assets/lab-tools/numa-first-touch.c), which initializes private anonymous pages either from one thread or from a static OpenMP team. Both paths then read the same data with a static parallel reduction. Its expected checksum is one per 64-bit element; it bounds allocation to 1–1024 MiB. Run only inside a test allocation with sufficient memory and inspect the actual team and masks. The fixture times the read reduction separately from allocation and initialization; it does not measure solver throughput or memory bandwidth directly.

```bash
cc -O2 -fopenmp -Wall -Wextra -o first-touch numa-first-touch.c
export OMP_DYNAMIC=FALSE
export OMP_NUM_THREADS=2
export OMP_PLACES=cores
export OMP_PROC_BIND=spread
./first-touch serial 8
./first-touch parallel 8
```

Determine a size that exceeds the relevant aggregate cache but fits available memory per policy, and compare both modes at identical size and thread placement. The 8 MiB smoke test establishes correctness only. A cache-resident case may reveal no remote-memory penalty. If inspecting a longer-lived solver, capture per-process resident placement at known phases using `numastat -p PID` (replace PID with your own solver's actual process ID). The Linux `/proc/PID/numa_maps` file can help locate the distribution of pages within mappings. Neither reports memory-controller bandwidth or per-load latency. Take per-phase samples while the process is active.

## Compare placement policies with the same scientific model

When the allocation covers multiple memory domains, create a matrix using the same mesh, stopping criterion, input, build, rank/thread count, and output schedule:

| Run | Change | Evidence to retain |
|---|---|---|
| A | Default allocation and application initialization | Actual thread affinity, page placement and solver residual |
| B | Same threads; application-supported parallel initialization or domain-local working sets | Page placement and same residual criterion |
| C | Explicit local-memory policy on a permitted multi-core NUMA node | Peak memory, failure status and time to solution |
| D | Interleave memory across permitted nodes | Same resource and accuracy evidence; allocation spread |

Use `numactl --cpunodebind=NODE --membind=NODE -- command` for C with a verified allowed node and supported launcher; `--membind` can fail if its selected domains cannot accommodate the allocation. For D use `numactl --interleave=NODES -- command` with the approved node list and unchanged CPU affinity. The placeholders represent the actual solver launch configured under your site scheduler; they are not literal executable commands. Be especially careful with MPI: wrapping the launcher may not enforce placement inside each remote rank. Validate per-rank policy and allocation on each node using site-supported rank launch options. If the scheduler or container rejects the policy, preserve its restrictions and run only supported configurations.

Repeat with the same model, alternate paired configurations, and compare the median and run-to-run spread of solver wall time, iteration count, residual or conserved observable, peak memory and allocation-hours. Avoid mixing a smaller in-memory solve with a larger out-of-core solve. An explicit memory policy that finishes faster but fails at realistic capacity is not a useful production setting.

## Adopt the change for an accepted problem class

Keep the original scheduler launch and configuration as the rollback. Promote the candidate per solver, input-size class and supported node type only after the result is equivalent within the agreed scientific tolerance and time-to-result improves reproducibly. Document the physical node topology and the memory headroom required. For another CPU generation, compiler, mesh or matrix family, repeat the test because optimal placement may change.

See also [OpenMP thread placement](/writing/openmp-thread-placement-oversubscription-acceptance/), [Intel CPU profiling](/writing/intel-vtune-pcm-core-cache-memory-analysis/) and [AMD CPU profiling](/writing/amd-uprof-ibs-core-cache-numa-analysis/).

Related engineering method: [Qualify Slurm memory binding against actual per-node CPU topology](/writing/slurm-memory-binding-local-rank-topology-qualification/).
