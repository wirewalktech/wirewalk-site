---
layout: post
title: Qualify Slurm memory binding against actual per-node CPU topology
seo_title: 'Slurm Memory Binding: Local Rank and NUMA Topology Qualification'
description: Validate Slurm 25.11 memory binding with per-node CPU domains, rank-local maps and observed memory residency; reject stale or repeated NUMA maps.
summary: An offline two-node topology model exposes fixed local-rank map errors and cyclical reuse, followed by a bounded target procedure for CPU affinity, memory policy and actual residency.
date: "2027-01-02T06:38:36-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/slurm-memory-binding-local-rank-topology-qualification/
tags: [HPC, Slurm, NUMA, CPU, Memory, Scheduling, Benchmarking]
content_type: Technical guide
domain: HPC resource allocation and local memory placement
reference_topics: [schedulers, os-kernel, hardware, benchmarking, parallel-programming]
---

On a dual-socket CPU cluster, a rank may be correctly bound to a set of cores but still allocate memory far from those cores. On a GPU cluster, data preparation and host-side communication can have additional locality constraints because PCIe devices and NUMA memory domains are not interchangeable. A procurement requirement stating that a scheduler supports NUMA binding is not sufficient to guarantee efficient placement of a scientific workload. Some fabrics, servers and images report different logical node IDs; even servers with nominally identical models can arrive with different firmware and NUMA configurations. The same fixed task-index-to-memory-domain list can be appropriate on one node and wrong on another.

This article scopes its Slurm interface references to version 25.11.0. The versioned [srun documentation](https://slurm.schedmd.com/archive/slurm-25.11.0/srun.html) describes the memory-binding options, their interaction with task/affinity and NUMA support, and the CPU-binding options. It recommends memory binding of none or local rather than other types for ordinary cases. The documented map_mem list maps task ranks on each node to NUMA IDs; the identical list is applied on every node, and its elements are reused cyclically if the task count is greater than the list length. The mask_mem option uses memory-node masks, not CPU masks; these hexadecimal bit masks and decimal or prefixed hexadecimal map IDs have different interpretation. Safely qualify these semantics against your effective task CPU assignment and per-node memory topology, not just job script arguments.

A memory capacity request and a locality policy are separate. The scheduler determines how much memory and which resources the job or step can use. A particular memory binding need not reserve the capacity available in the chosen NUMA nodes. The Linux [NUMA memory policy documentation](https://www.kernel.org/doc/html/v6.12/admin-guide/mm/numa_memory_policy.html) explains that cpuset restrictions take priority over NUMA memory policy. It also distinguishes process/thread and memory-range policies and describes allocation under the respective policies. The [procfs documentation](https://www.kernel.org/doc/html/v6.12/filesystems/proc.html) provides status masks and numa_maps residency and policy evidence. These Linux 6.12 interfaces are the documentation baseline; check the deployed kernel, Slurm task plugins and scheduler configuration.

## Distinguish the allocation, policy and residency

An allocation request for two tasks with two CPUs each per node says nothing about which logical CPUs will be assigned or how they relate to memory domains. Slurm's CPU and memory binding resolution can differ, and configured defaults can change by node, partition or task plugin. An explicit fixed mask may not be honored under partial CPU allocations; srun documentation cautions that explicit CPU masks or bindings are honored only when every available CPU on a node is allocated to the job step. For predictable explicit memory maps the same documentation recommends allocating all CPUs for each node. Do not bypass site resource policy to get a convenient fixed map. Select a suitable isolated test allocation and capture actual effective data; when exclusive access is not approved, prefer a supported automatic or local binding policy.

The Slurm configuration version is also material: the [25.11.0 slurm.conf documentation](https://slurm.schedmd.com/archive/slurm-25.11.0/slurm.conf.html) defines TaskPlugin and scheduler configuration settings. Verify actual site settings and plugin capabilities rather than assuming every resource allocation uses task/affinity or that a verbose option establishes physical placement. The application may set its own affinity or memory policy after launch, or allocate memory in an initialization thread rather than the final worker. File-backed/shared pages and existing allocations may have different provenance than newly allocated anonymous pages. Keep them separate.

| Layer | Evidence | Reject when |
| --- | --- | --- |
| Requested allocation | Task count, CPUs/task, memory, site constraints | Proposal cannot be admitted by the scheduler |
| Actual allocation and step | Granted tasks and resources | The launch uses a different or unintended step allocation |
| Per-task CPU affinity | Effective CPU mask and local-rank identity | CPUs do not belong to intended allocation/domains |
| Allowed memory | Actual memory-node mask | Selected domain conflicts with granted scope |
| Memory policy | Effective task and VMA policy | Requested policy is unsupported or not applied |
| Physical page residency | First-touch and mapping evidence after real allocations | Pages are inaccessible, misplaced or not actually allocated |
| Result and cost | Accepted work, correctness and elapsed resource usage | Fast run performs different numerical work |

## Exercise a known-answer local-rank policy model

Two synthetic nodes each have two NUMA domains and two tasks. The model gives each local task a CPU mask and associates every CPU with an explicit local memory-domain ID. Node B intentionally has the inverse numeric relation between CPU sets and memory IDs. This is not an assertion that a specific server ships such a topology; it is an adversarial test of assuming domain labels mean the same thing everywhere. The model defines a locality gate requiring each task's selected target domain to equal the single domain of its assigned CPUs.

A fixed map with elements zero and one passes on Node A but fails for both local tasks on Node B. A list containing just zero repeats for the second task and produces a different set of mismatches. The modeled local policy chooses the domain associated with the actual supplied CPU mask. It has no mismatches under these simplified assumptions. This is only a metadata oracle; it does not execute Slurm, allocate memory on NUMA nodes, simulate kernel fallback or infer actual physical placement. A mask covering multiple domains needs a separately specified locality objective rather than selecting an arbitrary local domain.

Save this as slurm_mem_binding_gate.py. The recorded transcript comes from a standard-library local Python execution.

```python
# Synthetic node-local topology and task placements, not a scheduler emulator.
# Each per-task allowed CPU set has one corresponding memory-local domain.
nodes = {
    "node-a": {0:0,1:0,2:1,3:1},
    "node-b": {0:1,1:1,2:0,3:0},
}
cpus = ((0,1),(2,3))

def qualify(mapping):
    bad = []
    for node, topo in nodes.items():
        for local_rank, mask in enumerate(cpus):
            local = {topo[cpu] for cpu in mask}
            target = (next(iter(local)) if mapping is None
                      else mapping[local_rank % len(mapping)])
            if local != {target}:
                bad.append((node,local_rank,target,tuple(sorted(local))))
    return bad

fixed = qualify((0,1))
cycled = qualify((0,))
local = qualify(None)
print("fixed_map_mismatches:", fixed)
print("single_entry_cyclic_mismatch_count:", len(cycled))
print("per_node_local_model_mismatch_count:", len(local))
assert fixed == [("node-b",0,0,(1,)), ("node-b",1,1,(0,))]
assert len(cycled) == 2 and not local
print("modeled verdict: reject fixed maps; test local policy natively")
```

```console
$ python slurm_mem_binding_gate.py
fixed_map_mismatches: [('node-b', 0, 0, (1,)), ('node-b', 1, 1, (0,))]
single_entry_cyclic_mismatch_count: 2
per_node_local_model_mismatch_count: 0
modeled verdict: reject fixed maps; test local policy natively
```

This demonstrates two errors that a launch log reporting two correct tasks per node would not expose. The local-rank map is not indexed by global MPI rank; the ordering restarts per node. An apparently sensible two-element fixed list therefore cannot be validated against only the topology of the first node. The model also does not establish that local allocation is always optimal: intentional interleaving, nearby memory to an accelerator, capacity limits and workload-specific data ownership can make other qualified policies appropriate.

## Probe actual placement in a reserved test allocation

Use a small owner-approved allocation of two representative compute nodes with enough permitted CPUs and memory. Record the Slurm version, exact task plugins, node image, kernel version, NUMA layout and allocated resource identity. Compare nodes from each intended hardware or firmware class before asserting a common map. Record whether the binding plugin and NUMA facilities are enabled, and whether the allocation has all CPUs required for a specific explicit-map test. Do not change the Slurm partition, CpuBind defaults or kernel-level memory policy to obtain a pass.

Inside an already granted two-node allocation with two tasks per node and at least two CPUs available per task, compare two sequential controlled launch policies. The shell wrapper prints per-node task identity and observed masks; numactl must be installed for the child policy readback. The local mode is deliberately not described as strict residency: the runtime memory allocation and actual VMA/page evidence still need to be inspected. The neutral baseline here requests explicit no memory binding while keeping CPU binding constant. These are proposed target commands, not a native Slurm execution for this article.

```bash
srun --nodes=2 --ntasks=4 --ntasks-per-node=2 --cpus-per-task=2 \
  --cpu-bind=verbose,cores --mem-bind=verbose,none \
  bash -c 'printf "host=%s local=%s rank=%s\n" "$(hostname)" "$SLURM_LOCALID" "$SLURM_PROCID"
    grep -E "^(Cpus_allowed_list|Mems_allowed_list):" /proc/$$/status
    numactl --show'

srun --nodes=2 --ntasks=4 --ntasks-per-node=2 --cpus-per-task=2 \
  --cpu-bind=verbose,cores --mem-bind=verbose,local \
  bash -c 'printf "host=%s local=%s rank=%s\n" "$(hostname)" "$SLURM_LOCALID" "$SLURM_PROCID"
    grep -E "^(Cpus_allowed_list|Mems_allowed_list):" /proc/$$/status
    numactl --show'
```

The shell status shows allowed masks, not proof of where pages reside. The child numactl process reports its inherited state; the application itself may change relevant policies later. Check whether the site treats the CPU allocation in threads or cores and whether the requested CPU binding admits two CPUs in the effective mask. If the output disagrees with the documented request, retain that discrepancy instead of assuming a default. Capture topology on every participating node using the site's approved lscpu and numactl inventory tooling. Validate mappings against actual IDs. If you intend to qualify map_mem or mask_mem despite the documentation's recommendation for none/local, do it as a separately approved whole-node test with a verified list for every local rank. Do not silently continue after a binding warning.

To establish residency, run a small test program as the actual task under each policy. Allocate a known modest byte budget that fits comfortably in the grant, fault it deliberately from the intended worker, retain the region and inspect the same process's /proc/self/numa_maps with matching mapping addresses. The file includes page counts by node and mapping policy; report counts and their page sizes rather than treating a line count as bytes. If the program uses multiple initialization threads, inspect the correct roles and workload allocation scheme. If the actual solver first touches pages differently, uses shared queues, file-backed data or a device transfer path, do not infer its residency from the small anonymous-memory control. Capture application-specific allocation and use separate, bounded probes.

For mixed accelerator nodes, add the accelerator's parent CPU locality and intended communication interface to the inventory. A CPU-local memory allocation may be remote relative to an assigned accelerator. A NUMA-aware launch should align the relevant workers, memory ownership and accelerator/NIC path while preserving actual resource and cgroup constraints. Multi-domain CPU masks and capacity pressure make that objective more complex than the one-domain synthetic example.

## Qualify performance only after correctness

Choose a representative solver test with fixed discretization, input, rank layout, thread count and convergence criteria. For each launch policy, retain the established placement evidence, check scientific correctness and compare accepted completed iteration time rather than only allocation time or aggregate CPU utilization. Include memory capacity and high-water mark, actual CPU runtime, time spent in communication and stalled phases as appropriate. For data-preparation workers on AI systems, retain valid batches and model output checks with identical data and device execution. No untested speedup is promised. A policy that produces inconsistent or incorrect scientific results must not win by being faster.

Acceptance requires effective CPU and memory scope on every node; no unexplained cyclical mapping; per-task observed policy where requested; representative memory locality after allocation; successful validated results and defensible cost relative to the baseline. Reject transfers from a single-node test to a mixed topology unless the actual node classes have been qualified. Keep the original job script and neutral launch policy to roll back a failed staged experiment. Terminate only the authorized test step if it hangs or threatens its granted limits; release the reservation through normal site procedures. The offline model requires no scheduler change and is reversible simply by deleting its scratch files.

## References and related work

- Slurm 25.11.0: [srun memory and CPU binding](https://slurm.schedmd.com/archive/slurm-25.11.0/srun.html) and [slurm.conf](https://slurm.schedmd.com/archive/slurm-25.11.0/slurm.conf.html).
- Linux 6.12: [NUMA memory policies](https://www.kernel.org/doc/html/v6.12/admin-guide/mm/numa_memory_policy.html) and [procfs](https://www.kernel.org/doc/html/v6.12/filesystems/proc.html).
- [HPC solver NUMA first-touch placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/) and [Slurm job-step resource isolation](/writing/slurm-exact-overlap-job-step-admission/) cover physical locality and allocation boundaries.
