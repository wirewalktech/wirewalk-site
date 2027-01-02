---
layout: "post"
title: "Qualify Linux adaptive-tick CPU placement for synchronized HPC jobs"
seo_title: "Linux nohz_full: HPC Adaptive-Tick and Housekeeping Tests"
description: "Validate Linux 6.12 adaptive-tick CPU masks, housekeeping placement, RCU offload and barrier timing before adopting a specialized HPC image."
summary: "Use explicit CPU and helper placement gates and matched short-iteration workloads to determine whether reducing scheduling ticks improves useful HPC completion."
date: "2027-01-02T02:33:32-05:00"
category: "HPC Architecture"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/linux-adaptive-tick-housekeeping-hpc-qualification/"
tags: ["Linux", "HPC", "CPU Placement", "nohz_full", "RCU", "Benchmarking"]
content_type: "Technical guide"
domain: "CPU and operating system performance"
reference_topics: ["hardware", "os-kernel", "parallel-programming", "schedulers", "benchmarking", "reliability"]
---

A tightly synchronized numerical solver may be limited by a small delay on one CPU rather than by average processor utilization. An MPI rank that arrives late at an iteration's synchronization point can leave other ranks waiting; a node image optimized for bulk throughput might behave differently under short-iteration work. Linux adaptive ticks are an optional mechanism for avoiding periodic scheduling-clock interrupts under specific conditions. They are not a switch that eliminates operating-system activity, and changes to housekeeping placement can move overhead into other resources that the solver still needs. Acceptance must compare validated whole-job completion and the competing housekeeping obligations.

The scope is ordinary CPU-bound HPC ranks on Linux 6.12, based on the [NO_HZ kernel documentation](https://docs.kernel.org/6.12/timers/no_hz.html) and [kernel guidance on per-CPU kthread jitter](https://docs.kernel.org/6.12/admin-guide/kernel-per-CPU-kthreads.html). Distribution patches, CPU hardware, kernel configuration and scheduler integration require their own qualification. This is not a real-time guarantee or a tuning recommendation for shared login nodes, storage servers or running production partitions. The local CPU-mask model was executed; no adaptive-tick kernel profile, interrupt reduction or application performance was measured.

## Establish the adaptive-tick eligibility boundary

Linux distinguishes periodic ticks, idle tick suppression and adaptive-tick operation. `CONFIG_NO_HZ_FULL` supports omitting periodic scheduling-clock ticks on appropriate CPUs that have a single runnable task. The boot argument `nohz_full=` selects candidate CPUs. At least one online CPU outside that set is required for timekeeping. A candidate's membership in the set does not mean that it continually runs without a tick; additional runnable tasks, POSIX CPU timers and other conditions may prevent effective tick suppression. The kernel documentation notes possible tradeoffs in user-kernel transition costs, scheduling statistics and multiplexed perf counters. Do not interpret lower scheduler tick counts as lower overall service latency without measurement.

Read-copy-update (RCU) callback processing on selected CPUs is offloaded in this configuration; the kernel's documentation explains that RCU callback kthread placement may still require explicit userspace policy. A callback offload is not proof that its worker executes on the CPUs you designated for non-solver activity. IRQs, workqueues, other kernel threads, system calls, page faults and application polling helpers may also interrupt solver work. Keep these effects separate from periodic scheduling ticks. The kernel's per-CPU kthread guidance lists different sources of jitter and methods for reducing them; no single boot parameter handles all of them.

An HPC scheduler may further constrain a process's effective cpuset or allow helper threads inside the same allocation. CPU IDs identify logical processors, not necessarily distinct physical cores. In a node image design, reserve explicitly audited housekeeping CPU capacity for scheduler daemons, system services, interrupt processing, callback offload and other background activity. If application communication or I/O helper threads are intentionally assigned to housekeeping CPUs, their placement must be within the allocation/site policy and their dedicated capacity included in the job's accounting. Do not accidentally place an MPI progress thread outside its permitted cpuset or across an unfavorable NUMA boundary. Housekeeping requirements also depend on the offered workload; a control daemon or fabric completion thread that cannot get CPU time can degrade the very solver the profile was meant to accelerate.

| Boundary | Required evidence |
|---|---|
| Kernel image | Exact kernel and config, boot parameters, candidate online mask |
| Compute placement | Scheduler-granted CPUs and every rank/thread effective affinity |
| Physical topology | Logical CPU, core, socket, NUMA node and SMT sibling identity |
| Housekeeping | Interrupt, service, RCU worker and helper placement policy and actual load |
| Workload | Fixed numerical inputs, verified correct solution, synchronized iteration profile |
| Recovery | Last validated boot entry, isolated maintenance access and drain procedure |

## Screen masks without touching kernel state

Save this local fixture as `nohz_screen.py`. It checks made-up online CPU IDs, a candidate adaptive set, rank affinities and reserved helper CPU IDs. It uses a conservative one-rank-per-logical-CPU policy and requires designated helpers to stay outside the adaptive set. This is a scheduler/application admission screen, not a kernel state machine or a count of scheduling ticks.

```python
# Synthetic online CPU IDs and effective task placement (not kernel state).
def expand(mask):
    if not mask:
        return set()
    ids = set()
    for part in mask.split(","):
        bounds = part.split("-")
        first, last = int(bounds[0]), int(bounds[-1])
        assert len(bounds) <= 2 and 0 <= first <= last < 4096
        ids.update(range(first, last + 1))
    return ids

def screen(online, adaptive, rank_cpus, helpers):
    online, adaptive = expand(online), expand(adaptive)
    if not adaptive <= online or not online - adaptive:
        return "invalid housekeeping boundary"
    if any(len(mask) != 1 or not mask <= adaptive for mask in rank_cpus):
        return "rank affinity held"
    occupied = set().union(*rank_cpus)
    if len(occupied) != len(rank_cpus) or occupied & helpers:
        return "shared logical CPU"
    if not helpers <= online - adaptive:
        return "helper placement held"
    return "candidate"

ranks = [{2}, {3}, {6}, {7}]
assert screen("0-7", "2-3,6-7", ranks, {0,4}) == "candidate"
assert screen("0-7", "0-7", ranks, {0}) == "invalid housekeeping boundary"
assert screen("0-7", "2-3,6-7", [{2},{2}], {0}) == "shared logical CPU"
assert screen("0-7", "2-3,6-7", ranks, {0,6}) == "shared logical CPU"
assert screen("0-7", "2-3,6-7", [{2,3}], {0}) == "rank affinity held"
assert screen("0-7", "2-3,6-7", [{2}], {3}) == "helper placement held"
print("separated rank/helper masks: candidate")
print("five adverse placement cases: held")
```

```console
$ python nohz_screen.py
separated rank/helper masks: candidate
five adverse placement cases: held
```

The valid-looking case has four distinct candidate CPUs for four independent ranks and two helper CPUs outside the candidate set. The disjointness checks must come before timing: a rank allowed on two candidate CPUs or two ranks sharing one may defeat the intended setup. The fixture does not reason about physical SMT siblings or NUMA placement, and must be augmented by actual topology information. Also, an affinity mask describes where a thread may execute, not whether it is runnable or currently using that CPU. The native trial must observe periodic activity and other interference during execution. Enforce a separate housekeeping capacity gate using measured service behavior; a nonempty mask is the minimum, not a quantitative sizing answer.

## Read-only inventory and staging plan

Use an isolated, maintenance-approved compute node cohort. Confirm a known-good boot profile and out-of-band recovery before any reboot. Compare a normal known-good profile against a candidate image with Linux 6.12 adaptive-tick support; never experiment with boot settings on a live allocation. Keep kernel package, userspace, power policy, microcode, firmware, affinity and numerical software the same where possible. If the baseline kernel must differ, identify that difference as a confound rather than assigning all changes to adaptive ticks.

Inventory commands below are proposed for the target staging node. They are read-only and were not executed against a target node.

```bash
uname -r
cat /proc/cmdline
cat /sys/devices/system/cpu/online
cat /sys/devices/system/cpu/nohz_full
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' /proc/self/status
ps -eLo pid,tid,psr,comm
cat /proc/interrupts
```

Identify the running kernel's configuration from the distribution's documented config source (often a boot config file or kernel-config interface where provided). Missing sysfs fields or permissions are unknown, not evidence that a feature is disabled. Read effective masks inside the **actual** scheduler-launched test tasks, including any communication/helper threads, rather than equating login-shell affinity to compute allocation. The `ps` column `psr` is a processor observation at sampling time, not a complete record of allowed placement. Read appropriate per-thread affinity from `/proc/PID/task/TID/status` for owned worker PIDs; avoid recording private command lines or unrelated application data. Inspect SMT sibling relationships and reserve separate physical cores for housekeeping in the first comparison to avoid confusing sibling interference with scheduling ticks.

Stage the candidate using the approved image provisioning mechanism with an explicit `nohz_full` list and a documented online non-adaptive set; no literal universal CPU mask is supplied. Verify the boot parameter, effective candidate mask and RCU/housekeeping policy after reboot, then confirm scheduler allocation and task affinity. A flag in the source image is not evidence that it booted. Do not unilaterally alter IRQ affinities or RCU callback threads; those changes may affect fabric, storage and system recovery and would need their own approved bounded experiments.

## Benchmark barriers and validate competing service capacity

For a short-iteration control, use a fixed number of ranks in an existing small synthetic MPI or threaded numerical workload. Use deterministic per-rank fixed work and a synchronized iteration boundary with a separately known final result. Collect local elapsed compute-to-boundary durations and whole-iteration duration with an appropriate elapsed clock; do not subtract cross-node absolute timestamps without a clock uncertainty contract. Fix rank placement, thread count, input, communication pattern and iteration count. Measure distributions including the slowest ranks, barrier wait, correct end-to-end completion and run-to-run variation. Label iteration counts and any warmup or reset policy. A valid comparison holds affinity and job size constant between normal and candidate boot profiles; otherwise CPU reassignment might explain the result.

Repeat a representative actual solver test with its numerical residual/tolerance, output invariants and full setup/finalization accounting. Include a mixed scenario that exercises authorized I/O or communication helper load without exceeding the node's agreed load envelope. Place the measurement and reporting helper outside adaptive CPUs when permitted, because instrumentation and extra runnable tasks can alter the condition being studied. Sample interrupt counts and approved kernel scheduling/tick tracepoints only after confirming their meaning and availability. Counts need matched time intervals, CPU identity and reset epoch; a generic interrupt total is not a scheduling-clock counter. Compare lightweight and traced runs separately, since tracing and excessive perf events can perturb adaptive tick operation. Verify that scheduler health and communication progress remain within their predeclared thresholds.

Promote only if candidate and actual placement are verified, numerical correctness holds, the owner's short-iteration and whole-job targets pass, and housekeeping continues to meet its own service boundaries. A case with more quiet CPU time but worse time-to-valid-result is not an optimization. If the profile fails, drain the test node, restore the previously validated boot entry through the site's approved procedure, reboot only the isolated node, recheck scheduler and housekeeping health, and rerun the baseline before returning it to service. No recommendation is made to disable thermal protections, use idle polling or change real-time priorities. There are no measured latency or throughput claims in this article.

## Related engineering guides

- [Effective cpuset placement](/writing/hpc-cgroup-cpuset-effective-placement-acceptance/)
- [OpenMP thread placement and oversubscription](/writing/openmp-thread-placement-oversubscription-acceptance/)
- [Perf counter multiplexing](/writing/perf-counter-multiplexing-qualification/)
