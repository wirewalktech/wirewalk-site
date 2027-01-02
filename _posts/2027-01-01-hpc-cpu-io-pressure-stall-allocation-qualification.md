---
layout: post
title: "Qualify HPC allocation CPU and I/O pressure with Linux PSI interval evidence"
seo_title: "Linux PSI CPU and I/O Stall Testing for HPC Job Allocations"
description: "Use Linux 6.12 cgroup v2 CPU and I/O pressure deltas, CPU throttling and application phase timing to distinguish oversubscription from storage stalls in HPC jobs."
summary: "Pair job-scoped pressure stall counters with the application timeline before changing core allocation, CPU quota or checkpoint placement."
date: "2027-01-01T15:28:37-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-cpu-io-pressure-stall-allocation-qualification/
tags: [Linux, cgroup v2, HPC, PSI, CPU, I/O, Observability]
content_type: Technical guide
domain: HPC host performance
reference_topics: [os-kernel, hardware, storage, observability, benchmarking, schedulers]
---

Many accelerator jobs spend their expensive allocation waiting for something other than accelerator math. A data-loader worker can wait for CPU time while a training process waits on the next input batch; a CFD simulation can have plenty of allocated cores but pause at a checkpoint while the filesystem processes its output. The resulting mean GPU utilization or CPU utilization may look nearly identical. Neither metric identifies whether more cores, storage headroom or a workload change would produce useful results.

Linux Pressure Stall Information (PSI) tracks resource-specific delay. This procedure is scoped to the [Linux 6.12 PSI interface](https://docs.kernel.org/6.12/accounting/psi.html) and [cgroup v2 resource accounting](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html), reviewed January 1, 2027. It focuses on CPU and I/O stalls within a scheduler allocation, not memory-limit or OOM diagnosis. Run the proposed observation procedure only within an approved staging allocation; the article's Python arithmetic fixture was executed locally against synthetic counters. No HPC application, cluster or storage hardware was exercised.

## Distinguish the counters before reading a chart

PSI provides partial-stall and full-stall accounting for supported resources. Partial stall is the time during which at least one runnable or resource-stalled task in the measured population waits on the resource; full stall is the more restrictive situation where every non-idle task in that population is stalled for that resource. The kernel documentation warns that machine-wide CPU full pressure does not have a meaningful definition, so the system interface reports zero for compatibility. Do not use that zero to certify that the CPU placement of a job is healthy.

Each line has recent averages over 10, 60 and 300 seconds and a counter of accumulated stall microseconds. An interval delta of that counter can be aligned with a scientific iteration, input stage or checkpoint. It is a time fraction, not the sum of the thread wait times, not core-seconds wasted and not a count of blocked jobs. CPU and I/O partial stall may overlap; adding their fractions does not define a combined delay percentage.

Averages useful for operations can dilute short periodic pauses. Counter deltas answer a more focused question: during the measured output flush, what fraction of the interval involved I/O stall in the actual job cgroup? Compare that answer with the same phase on a correct reference run.

## Identify the measured job, not the login session

Run the following with the scheduler-authorized user inside a representative compute step, not on a login node. It assumes the process is on a unified hierarchy at the standard mount point and sees the matching cgroup namespace. In a container or custom cgroup layout, first confirm the mount and namespace against the host administrator's mapping. Refuse to treat a root-cgroup sample as evidence about an isolated job.

```bash
findmnt -n -t cgroup2 -o TARGET
cat /proc/self/cgroup
cat /proc/sys/kernel/random/boot_id
uname -r
```

Locate the cgroup using the unified `0::` path and the corresponding cgroup2 mount. The next shell fragment assumes the host mount is exactly `/sys/fs/cgroup`, and that the observer has joined the target step's allocation. Merely joining the same node with a new independent job step may produce a different cgroup. Where a delegated monitoring process knows the scheduler's verified target path, use that specific path instead.

```bash
cg_rel=$(awk -F: '$1 == "0" && $2 == "" {print $3}' /proc/self/cgroup)
test -n "$cg_rel" && test "$cg_rel" != "/" || exit 2
cg="/sys/fs/cgroup$cg_rel"
stat -Lc 'device=%d inode=%i' "$cg"
for f in cpu.pressure io.pressure cpu.stat cpu.max          cpuset.cpus.effective cpuset.mems.effective io.stat; do
    if test -r "$cg/$f"; then
        printf '\n--- %s ---\n' "$f"
        cat "$cg/$f"
    else
        printf '\n--- %s unavailable ---\n' "$f"
    fi
done
```

The files may be absent depending on kernel configuration, delegation and controllers. Missing fields are evidence unavailable, not a measurement of zero. Record the job and step identifiers, node, cgroup identity and boot ID. Use `stat` and the boot identifier with each window; if the scheduler destroys and recreates the cgroup during requeue, do not subtract across generations. Even an inode can eventually be reused, so also associate samples with the actual job's observed lifecycle. If a container changes namespace, do not silently merge captures taken on both sides of that boundary.

## Capture a phase-aligned comparison

Hold the input, binary, thread count, MPI rank layout and numerical acceptance criteria constant. Use independent test filenames in quota-limited scratch; avoid interfering with others' jobs. For the baseline, record application wall time and phase boundaries, then collect a short pressure sample series. Repeat with matching start/end synchronization on each relevant node. Use monotonic time on each node for elapsed intervals, not wall-clock differences across independently drifting clocks.

Poll read-only accounting before and after each phase; additionally log `cpu.stat` and effective CPU placement. `cpu.stat` can report the number of bandwidth-control periods in which throttling occurred and accumulated throttling time when the controller is enabled. A CPU stall delta accompanied by increased throttling is a reason to inspect quota and thread count, including ancestor controls. It does not automatically establish that the particular cgroup's configured quota is the only constraint. A high CPU stall fraction with nominally unthrottled CPU accounting suggests checking runnable-worker demand, placement and other interference rather than removing quotas. Inspect `io.stat` for per-device counters where available; a network filesystem may not expose the full server-side cause through local block-layer counters.

Choose one intervention at a time. In a staging CPU-only run, correcting an excessive data-loader thread count can be tested without changing cluster policy. In a storage experiment, keep job geometry fixed and place the test's checkpoint files on the approved alternative scratch target. Measure checkpoint completion and readback integrity. Do not change the simulation's output cadence or discard checkpoints to obtain an apparently better result.

## Calculate the interval without inventing observations

This Python fixture is a closed arithmetic model for two synthetic captures. It enforces consistent generation, elapsed time and monotonic counters. It rejects missing rows or malformed values rather than classifying them as a healthy measurement.

```python
def pressure_fraction(first, second, elapsed_us, generation_same):
    if not generation_same or elapsed_us <= 0:
        raise ValueError("invalid observation window")
    for value in (first, second):
        if type(value) is not int or value < 0:
            raise ValueError("counter unavailable or invalid")
    delta = second - first
    if not 0 <= delta <= elapsed_us:
        raise ValueError("counter reset or inconsistent elapsed window")
    return 100.0 * delta / elapsed_us

cpu = pressure_fraction(200_000, 350_000, 500_000, True)
io = pressure_fraction(900_000, 950_000, 500_000, True)
assert (cpu, io) == (30.0, 10.0)
print(f"synthetic CPU some={cpu:.1f}% IO some={io:.1f}%")
for a,b,dt,same in [(9,8,100,True), (0,11,10,True),
                    (0,1,0,True), (2,3,5,False), (None,1,3,True)]:
    try:
        pressure_fraction(a,b,dt,same)
        raise AssertionError("inconsistent interval accepted")
    except ValueError:
        pass
print("five inconsistent intervals rejected")
```

The actual local computation printed `synthetic CPU some=30.0% IO some=10.0%` and `five inconsistent intervals rejected`. These numbers are input-defined, not observed scheduler behavior or performance.

When applying this logic to captured PSI data, record how the time denominator was measured and retain the raw text. Small timing inconsistency between separate reads can technically cause an apparent fraction outside the expected interval; reject the sample and correct the acquisition method. Do not clamp or normalize it into a passing value.

## Decision and exit criteria

Use a private comparison table with workload outcome, phase duration, PSI fractions, CPU-throttling delta, requested and effective cores, checkpoint readback and accepted output metric. Keep observed storage-target metrics and filesystem traces alongside job PSI if available.

- CPU pressure falls and the accepted result takes less time: investigate whether the change improved useful CPU service without displacing delays or increasing the billed allocation disproportionally.
- I/O pressure falls but output or restart validation fails: reject the candidate. It did less useful work.
- Pressure shifts from I/O to CPU: it may indicate a bottleneck migration; measure complete workload time rather than celebrating only the changed phase.
- Both pressures are low but phase time remains poor: consider GPU synchronization, network communication, memory bandwidth and algorithm behavior. PSI does not instrument every accelerator or network wait.
- Missing, reset or cross-generation samples: rerun and label the first comparison incomplete.

Before adopting the candidate, repeat with the representative concurrency and run length permitted by the test allocation. Report variability, failure cases, configuration scope and cost per accepted workload. No universal threshold is implied by the example values; the application owner must set the latency and correctness gate. Rollback is a return to the original job submission and scratch placement. The read-only observation itself needs no kernel or scheduler rollback.

Related: [CPU frequency policy placement](/writing/hpc-cpufreq-policy-placement-qualification/), [checkpoint I/O isolation](/writing/cgroup-io-controller-checkpoint-isolation/) and [Slurm efficiency accounting traps](/writing/slurm-efficiency-accounting-traps/).

Related engineering method: [Qualify per-thread Linux scheduling intervals before blaming HPC fabric stalls](/writing/linux-schedstat-thread-runqueue-interval-qualification/).
