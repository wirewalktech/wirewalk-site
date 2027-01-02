---
layout: post
title: "NWChem: qualify distributed memory per rank before increasing MPI concurrency"
seo_title: "NWChem 7.2.3 Global Arrays Memory and MPI Rank Budget"
description: "Size NWChem memory regions per rank, verify job-level memory headroom, and compare scientifically valid calculations at different MPI densities."
summary: "Do not confuse NWChem's per-process memory directive with an allocation limit; test shared-array capacity, private memory and accepted energy results together."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/nwchem-global-array-memory-rank-budget/
tags: [NWChem, Global Arrays, Electronic Structure, MPI, Memory, Slurm]
content_type: How-to
domain: HPC application performance
application: NWChem
app_family: open-scientific-applications
reference_topics: [applications, hardware, parallel-programming, benchmarking]
---

Increasing the MPI process count for a distributed quantum-chemistry job can change its memory requirement even while the molecular input remains fixed. NWChem allocates private working regions and a distributed region for global arrays. A generous per-process allocation on a lightly loaded node can exceed the node's safe capacity after increasing rank density. Conversely, shrinking the per-process region without checking the algorithm can cause an otherwise adequate allocation to fail internally.

This procedure targets NWChem 7.2.3. The project's [7.2.3 maintenance release notes](https://github.com/nwchemgit/nwchem/blob/master/release.notes.7.2.3.md) identify Global Arrays 5.8.2 in the release; confirm the toolkit actually linked in the local build. The project's [Memory directive](https://nwchemgit.github.io/Memory.html) and [Running NWChem](https://nwchemgit.github.io/Running.html) manuals are live unversioned references, so verify their syntax and startup memory readback on the installed 7.2.3 build. Sources reviewed January 1, 2027. This is a documented commissioning procedure; no NWChem executable or job-level memory measurement was available here. Only the arithmetic fixture below was executed locally.

## Separate three memory budgets

The memory directive describes three categories: stack, heap, and global array region. The first two are private working regions, while the global region contributes to distributed shared-array allocation. The documented default division allocates one quarter each to stack and heap and half to global memory. Explicit category allocations can override that division. This concerns NWChem's allocator, not a universal scheduler or operating-system limit.

A node's corresponding admission test has three levels:

1. **Algorithm capacity:** does the selected method have the required global and private allocations? Not every quantum-chemistry task uses the regions in identical ways.
2. **Per-rank declared memory:** multiplying a uniform per-rank request by local ranks gives a planning bound for declared regions.
3. **Node/job memory accounting:** operating-system overhead, MPI buffers, communication registration, shared libraries, stacks, numerical-library workspaces and allocation-policy differences are not necessarily covered by the NWChem directive. Measure the actual job peak.

Do not assume a declared total is immediately resident, or that doubling ranks halves every global array or per-rank memory object. Some communication or replicated structures have different scaling. Even on a non-uniform NUMA node, the overall memory constraint is not a guarantee that each process can access local memory at useful bandwidth.

## Build an admission matrix before allocating nodes

Select an approved energy calculation representative of the target method and basis, not a trivial molecule chosen solely to finish quickly. Preserve the exact geometry, charge, multiplicity, method, exchange-correlation or correlation settings, basis and convergence policy. Pin the compiled NWChem, Global Arrays and MPI builds, numerical libraries, rank layout and thread counts. A different backend can alter memory accounting and performance, so version and toolkit changes require a separate qualification.

For example, the following *fragment* is a proposed explicit 512 MiB per-rank declaration, expressed in bytes. Place it once in a fresh input before the task; use the application's original method and validated input for the remainder.

```text
memory total 536870912 byte
```

If a local build rejects this unit form or reports a different allocation, stop and consult that binary's matching documentation; do not silently substitute a different unit. The default region partition, reported at startup, must be checked. When tuning global versus private allocations, keep total declared size fixed initially and change one balance at a time. The named region sizes must fit the total and must not starve an otherwise successful task. Keep the accepted baseline as a separate input.

On a node with a known job memory limit (M), reserved margin (H), and (r) colocated MPI ranks, the *declared-only* test is `r × B ≤ M − H` for a per-rank declared size (B). The margin is a proposed engineering assumption, not measured overhead or a recommendation for production use.

The Python 3 fixture below checks arithmetic only. The eight GiB capacity and one GiB reserve are deliberately small synthetic numbers; they are not observations of a particular cluster.

```python
MiB = 1024**2
GiB = 1024**3
limit = 8 * GiB
reserve = 1 * GiB
per_rank = 512 * MiB
for ranks in (8, 12, 16):
    declared = ranks * per_rank
    allowed = declared <= limit - reserve
    print(f"{ranks:2d} ranks: {declared/GiB:.1f} GiB, "
          f"declared-budget {'PASS' if allowed else 'HOLD'}")
assert 8 * per_rank <= limit - reserve
assert 16 * per_rank > limit - reserve
```

The local Python run produced:

```text
 8 ranks: 4.0 GiB, declared-budget PASS
12 ranks: 6.0 GiB, declared-budget PASS
16 ranks: 8.0 GiB, declared-budget HOLD
```

The fixture rejects 16 colocated ranks under the assumed margin before a job is submitted. It does not establish that the eight- or twelve-rank NWChem job will fit, converge, or perform well. For heterogeneous rank placement, calculate the bound independently at the busiest node, not just across the aggregate allocation.

## Run the fixed task safely

Use separate working and scratch directories because the program may create restart and database files. Do not share a scratch prefix between test tasks. Confirm the site-approved launcher and allocated ranks, then run the original job with the single proposed directive change. This command assumes eight assigned MPI ranks and a corresponding one-thread-per-rank CPU allocation.

```bash
cd trial-r08
export OMP_NUM_THREADS=1
/usr/bin/time -p mpiexec -n 8 nwchem case.nw > case.out 2> case.time
```

Save actual rank placement, startup allocation statements, all task convergence statuses, final energies in identical units, and the wall-clock accounting. Confirm the exit status in the launcher. If the selected task computes gradients, compare forces or gradients using atom ordering, components and an agreed tolerance. For a sequence of tasks, confirm each task finished; matching the first reported energy is not sufficient.

Measure actual job memory using authorized scheduler accounting or job-specific cgroup telemetry. A maximum resident value for one MPI task is not the total of concurrent node usage, while a sum of independent per-task peaks is not a simultaneous observed peak. Refer to the [Slurm job failure and memory diagnostics guide](/writing/slurm-job-failure-memory-exit-code-debugging/) and [Linux cgroup memory-pressure guide](/writing/linux-cgroup-memory-pressure-triage/) for the measurement distinction. If a site's accounting cannot distinguish these cases, report that limitation and use a controlled monitoring method before approving dense placement.

## Decide on ranks, not merely memory

Compare repeated runs at a fixed local rank count before changing region balance or node count. Record failures caused by allocator exhaustion, operating system memory pressure, or scientific divergence separately. A memory-policy failure is not equivalent to a slow SCF convergence, even if both result in an unsuccessful batch job.

For each shape, report accepted calculation count, wall time, allocated core-hours per accepted result, job-level memory headroom and memory locality. If doubling ranks causes repeated allocation failures or gives a lower cost per successful result only before failures are counted, reject that profile. If memory density is the limiting factor, spread ranks to more nodes only after communication overhead and cost have been tested. Preserve the previous known-good directive and placement; restoring that configuration is the operational rollback.

This procedure complements the [scientific workload collection](/applications/open-scientific-applications/) and [NUMA first-touch benchmarking guide](/writing/test-hpc-solver-numa-first-touch-memory-placement/). The goal is to qualify the combined application allocator, Global Arrays data path and real cluster memory budget rather than assuming a large allocation is sufficient.

Related engineering method: [NWChem DFT: qualify numerical quadrature by molecular orientation and gradient](/writing/nwchem-dft-quadrature-orientation-qualification/).
