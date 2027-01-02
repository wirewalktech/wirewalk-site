---
layout: post
title: "HPC CPU placement: validate cgroup effective masks against each rank"
seo_title: "Linux cgroup v2 Effective Cpuset and HPC CPU Placement"
description: "Detect mismatches between scheduler CPU allocation, cgroup v2 effective CPU and NUMA masks, and actual MPI rank or thread affinity."
summary: "A read-only Linux cgroup v2 and MPI placement method that proves assigned physical cores, effective CPU and memory-node masks, per-thread affinity and correctness."
date: "2027-01-01T16:39:08-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-cgroup-cpuset-effective-placement-acceptance/
tags: [HPC, Linux, cgroup v2, MPI, NUMA, Affinity, CPU scheduling]
content_type: Technical guide
domain: HPC operations
reference_topics: [schedulers, os-kernel, hardware, parallel-programming, benchmarking]
---

A batch allocation requesting eight CPUs does not necessarily mean eight online logical CPUs are usable by the rank threads, much less eight physical cores local to the intended memory or accelerator. Scheduler information, kernel cgroup masks and live thread affinity are different objects. Comparing all three prevents a class of silent performance regressions that a job's successful exit cannot diagnose.

## Identify what the scheduler actually promised

This procedure targets Linux 6.12's cgroup v2 interface, a site-managed batch allocation on a dedicated test node and ordinary domain cgroups. Confirm the node kernel and scheduler version, cgroup filesystem and namespace, whether CPU IDs are scheduler-local or Linux logical IDs, and the site's SMT/NUMA policy. The official [Linux 6.12 cgroup v2 documentation](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html#cpuset) defines the kernel-level files used here. Do not assume a scheduler's job summary is a Linux CPU-ID map.

Obtain the authoritative expected map from the scheduler operator: Linux logical CPU IDs scoped to this node, the allowed NUMA nodes, intended ranks and threads, any planned SMT sibling sharing, and whether ranks must each be bound or may use the entire allocation. For a placement contract requiring disjoint physical cores, count the physical core identifier as the pair of socket and core IDs, not just the logical CPU count.

A useful hierarchy for a per-rank placement check is:

| Evidence layer | Question |
|---|---|
| Scheduler contract | Which resources are allocated on this node, with what binding policy? |
| Cgroup requested masks | What is configured for this cpuset or inherited from above? |
| Cgroup effective masks | Which CPUs and memory nodes are granted by the kernel now? |
| Each rank/thread status | What is this thread permitted to run on or allocate from? |
| Workload outcome | Did the configured workload produce valid results and acceptable useful work? |

The first four do not establish where actual memory pages reside or which CPU executed each instruction.

## Capture assigned and effective masks

From a reserved allocation, with a known running rank identifier, save the raw PID-to-cgroup relationship and host logical topology. Confirm the observer has the same PID and cgroup namespace view as the target before interpreting paths.

```bash
uname -r
findmnt -t cgroup2 -o TARGET,ROOT,FSTYPE,OPTIONS
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
cat "/proc/$RANK_PID/cgroup"
cat "/proc/$RANK_PID/status"
```

Do not assume the path displayed by `/proc/$RANK_PID/cgroup` can always be prefixed with `/sys/fs/cgroup`. A namespace and mount root can change how it must be resolved. Use the verified cgroup2 mount and path mapping, then record the following only if the target cgroup exposes these files:

```bash
for f in cgroup.type cpuset.cpus cpuset.cpus.effective \
         cpuset.mems cpuset.mems.effective; do
  printf '%s: ' "$f"
  cat "$RANK_CGROUP/$f"
done
```

Here `RANK_CGROUP` is the operator-confirmed resolved directory for the actual process. Repeat for each relevant rank cgroup and ancestors when needed to understand how a requested mask became effective; do not inspect unrelated jobs. This simple procedure scopes to domain placement. A threaded subtree needs explicit per-thread cgroup evidence and different evaluation.

The requested `cpuset.cpus` value can remain fixed across CPU hotplug. The effective mask reflects resources granted by ancestors and current online CPUs. If a requested mask is empty, it inherits availability from above; the Linux documentation also specifies fallback behavior when no requested CPUs can be granted. The corresponding NUMA memory-node files distinguish configuration from actual availability in the same way. Do not infer that an empty requested file means no resources, or that a nonempty configured value proves every ID is currently granted.

## Verify each rank thread

Choose a representative, bounded test with deterministic output (for example, a fixed decomposition with known numerical tolerance). After MPI/OpenMP initialization and team creation, have the test harness synchronize at a point where the intended rank and worker threads exist. Get the site's verified rank-to-PID map. Inspect thread-level status from the approved live allocation:

```bash
for thread in /proc/"$RANK_PID"/task/*; do
  printf '\n%s\n' "$thread"
  grep -E '^(Pid|Cpus_allowed_list|Mems_allowed_list):' "$thread/status"
done
```

Require complete intended workload-thread coverage, or classify the case inconclusive. If threads exit during the snapshot, repeat at a controlled barrier; a successful loop without all expected participants is not sufficient. Account explicitly for runtime helper threads. A main rank's CPU affinity can differ from worker affinity; reading only the main rank is not enough.

Compare allowed masks against that rank's effective set, site-assigned logical CPU map and physical core sharing policy. An allowed mask is a constraint, not observed CPU usage. For memory, effective and allowed nodes do not establish actual NUMA placement. First-touch or allocator policy requires a separate controlled memory-page test, as covered in the related solver guide. With the same numerical test, repeat a small, bounded run with a fresh allocation after any operator correction; compare checksum or numerical error, elapsed time and variation with a known-good baseline.

## Run a coverage and topology gate

The following Python 3 fixture uses synthetic, normalized masks and a toy two-socket topology. The example demands one disjoint physical core per compute rank (one worker in this miniature model), no unintended overlap with SMT siblings, and a recorded memory-node set exactly as expected for each rank. Adapt policies to the site; some OpenMP layouts correctly allow several logical CPUs or more than one memory node per rank.

```python
def cpulist(s):
    out = set()
    for item in s.split(","):
        ends = item.split("-")
        if len(ends) not in (1, 2) or not all(x.isdigit() for x in ends):
            raise ValueError("bad list")
        a, b = int(ends[0]), int(ends[-1])
        if a > b or b > 65535:
            raise ValueError("bad range")
        out.update(range(a, b + 1))
    return out

topo = {0: (0, 0), 4: (0, 0), 1: (0, 1), 5: (0, 1),
        2: (1, 0), 6: (1, 0), 3: (1, 1), 7: (1, 1)}
expected = {"r0": {"cpus": "0,4", "mems": "0"},
            "r1": {"cpus": "2,6", "mems": "1"}}

def gate(rows, effective, effective_mems):
    if len(rows) != len(expected) or {r[0] for r in rows} != set(expected):
        return "FAIL rank coverage"
    assigned = set().union(*(cpulist(r["cpus"]) for r in expected.values()))
    if cpulist(effective) != assigned or cpulist(effective_mems) != {0, 1}:
        return "FAIL effective allocation"
    used_cores = set()
    for rank, cpus, mems in rows:
        allowed = cpulist(cpus)
        if not allowed or not allowed <= cpulist(effective):
            return "FAIL affinity outside effective allocation"
        if not allowed <= cpulist(expected[rank]["cpus"]):
            return "FAIL rank placement"
        cores = {topo[cpu] for cpu in allowed}
        if len(cores) != 1 or used_cores & cores:
            return "FAIL physical core policy"
        if cpulist(mems) != cpulist(expected[rank]["mems"]):
            return "FAIL allowed memory nodes"
        used_cores.update(cores)
    return "PASS normalized placement only"

rows = [("r0", "0,4", "0"), ("r1", "2,6", "1")]
print("complete:", gate(rows, "0,2,4,6", "0-1"))
print("grant reduced:", gate(rows, "0,2,4", "0-1"))
print("cross-rank:", gate([rows[0], ("r1", "4", "1")], "0,2,4,6", "0-1"))
print("wrong NUMA:", gate([rows[0], ("r1", "2,6", "0")], "0,2,4,6", "0-1"))
print("missing rank:", gate(rows[:1], "0,2,4,6", "0-1"))
```

Local execution against synthetic masks:

```console
complete: PASS normalized placement only
grant reduced: FAIL effective allocation
cross-rank: FAIL rank placement
wrong NUMA: FAIL allowed memory nodes
missing rank: FAIL rank coverage
```

Real normalization requires all workload threads, the exact online topology, and validation of the scheduler's CPU-ID mapping. This is a known-answer fixture, not a parser of scheduler or kernel output and not an observed placement of MPI ranks.

## Decision and restoration

Treat a mismatch as an allocation or binding investigation, not a reason to write to a live cpuset. Linux documents possible memory migration when an active cpuset's memory-node setting changes, and not all pages necessarily migrate. Do not rewrite live `cpuset.cpus`, `cpuset.mems` or thread affinities on the cluster from this procedure. Have authorized administrators correct topology or resource policies under change control and acquire a fresh test allocation. Release test jobs normally, ensure there are no orphaned processes and confirm the restored scheduler baseline.

Accept the placement only with complete per-thread evidence matching the agreed maps, valid numerical results and separate performance measurements. If resource visibility is correct but performance still fails, investigate actual memory locality, rank communication and competing execution rather than loosening isolation as a first response.

### Primary references

- [Linux 6.12 cgroup v2 controller documentation — Cpuset](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html#cpuset).
- [Linux 6.12 kernel proc filesystem documentation](https://docs.kernel.org/6.12/filesystems/proc.html).

### Related Wirewalk references

- [HPC task-limit and launch-headroom acceptance](/writing/hpc-task-limit-launch-headroom-acceptance/).
- [Slurm cgroup v2 GPU isolation validation](/writing/slurm-cgroup-v2-gpu-isolation-validation/).
- [HPC solver NUMA first-touch and memory placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/).
- [Wirewalk Reference Library](/library/).

Related engineering method: [Audit ancestor CPU bandwidth quotas before sizing HPC host workers](/writing/hpc-cgroup-cpu-bandwidth-ancestor-quota-admission/).

Related engineering method: [Qualify relative and static NUMA memory policies across HPC allocations](/writing/linux-numa-relative-static-memory-policy-qualification/).

Related engineering method: [Qualify Linux adaptive-tick CPU placement for synchronized HPC jobs](/writing/linux-adaptive-tick-housekeeping-hpc-qualification/).
