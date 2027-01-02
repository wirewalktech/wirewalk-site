---
layout: post
title: Qualify per-thread Linux scheduling intervals before blaming HPC fabric stalls
seo_title: 'Linux schedstat: HPC Thread Runtime and Runqueue Delay Qualification'
description: Measure task-scoped Linux scheduler counter deltas and identity, reject counter regressions and distinguish CPU runqueue wait from blocked time before diagnosing HPC stalls.
summary: A bounded native Linux check establishes runtime-counter activity; a synthetic interval validates delta handling and a target procedure separates runqueue evidence from application waiting.
date: "2027-01-02T06:38:36-05:00"
category: HPC Operations
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/linux-schedstat-thread-runqueue-interval-qualification/
tags: [HPC, Linux, Scheduler, Observability, CPU, Runqueue, Benchmarking]
content_type: Technical guide
domain: HPC host-side scheduling observability
reference_topics: [os-kernel, observability, benchmarking, reliability, schedulers]
---

An MPI rank waiting behind a slow peer and an accelerator process waiting for its next batch can both leave valuable hardware underutilized. If an input worker was runnable but did not receive CPU time, buying storage bandwidth might do little. If that worker was blocked on data rather than waiting in the CPU scheduler's run queue, a higher CPU priority might not help. CPU usage collected at a node or job level cannot by itself distinguish those situations, and a low average can obscure starvation of one critical worker. A scheduler counter attached to a specific Linux thread supplies another part of the diagnosis: time accumulated executing, time accumulated runnable but waiting for a CPU, and a count of scheduling slices.

The documented interface baseline is the Linux 6.12 [scheduler statistics description](https://www.kernel.org/doc/html/v6.12/scheduler/sched-stats.html), which specifies the three fields of /proc/PID/schedstat: CPU time in nanoseconds, waiting time in a run queue in nanoseconds and timeslices run. The [Linux 6.12 procfs documentation](https://www.kernel.org/doc/html/v6.12/filesystems/proc.html) describes process and task state, including CPU and memory-node masks. Check your deployed kernel version, build configuration, runtime controls and vendor backports before relying on any of these observations. Not every kernel or collector exposes useful runqueue-delay statistics. The local native check here runs on Linux 6.18.64 and establishes the presence and advancement of the runtime field for its own thread, not CPU contention statistics for a real cluster or a guaranteed equivalence between those releases.

## Establish the unit and owner

For a multithreaded rank, the task that handles data progression may be different from the main rank thread. Use the intended thread's procfs task directory rather than pretending a read of the leader's schedstat aggregates every worker. If the process has threads with different affinities or cgroup placements, identify their roles before measuring. An MPI progress worker, Python data-loader worker process, CPU-only preprocessor, GPU submission thread and checkpoint writer are all plausible candidates. A sum over all running threads is not a wall-clock time, since many can execute or wait simultaneously. A per-thread interval can be more informative than the misleading aggregate.

Counters are cumulative. If a thread has consumed CPU for hours, the difference between two snapshots in the same counter generation is what matters for a ten-second diagnosis. Every sample must retain a monotonic timestamp, the task's identity and the counter schema. A numeric PID or TID by itself can be reused after a thread exits. On the target, distinguish host identity and boot epoch, PID namespace, process start generation (procfs stat start-time field, interpreted with the running kernel), thread ID and thread start generation. Guard against races when collecting identifiers and counters from separate reads; reject a disappearing or replaced task and record a coverage gap. Treat every process or allocation restart as a new series unless a documented identity and generation scheme proves continuity. Do not expose user process names, job arguments or private identifiers in a public report.

A single thread's elapsed monotonic time, accrued runtime, accrued runnable wait and slice count provide different information. Subtracting two reads is appropriate only with an unchanged identity and monotonic counters. A wait delta divided by wall time can indicate a fraction of the interval spent recorded waiting; its meaning depends on accounting boundaries. Scheduler accounting may advance at particular scheduling transitions, and the collector can read across those boundaries. Do not require strict nanosecond reconciliation to wall time without allowing sampling error and accounting granularity. Neither a timeslice count nor a runqueue delay tells why a process was sleeping. Runtime plus runnable wait is not necessarily total elapsed time; idle sleeping, I/O, synchronization and many other blocked-state causes are not all runqueue wait. A wait counter of zero is not proof of no contention without establishing that recording is functional, and short runs can round or account late.

| Evidence | Interpretation | Important limit |
| --- | --- | --- |
| Runtime delta | CPU execution accrued by sampled task | Does not count accepted solver work |
| Runqueue wait delta | Recorded scheduler waiting while runnable | Does not directly identify I/O or synchronization waits |
| Timeslice delta | Recorded scheduling slice activity | Not a count of data batches or missed deadlines |
| CPU affinity / cgroup scope | Where the task is permitted to execute | Does not prove actual residency or exclusivity |
| Application phase and progress | Domain-specific useful work completed | Must be aligned to interval and identity |
| Missing/regressed counter | Cannot reconcile generation or coverage | Do not impute a healthy zero |

## Reproduce a bounded native read

This fixture reads its own current thread's counters from /proc/thread-self/schedstat, does a bounded amount of CPU work and reads again. The use of thread-self confines observation to the executing thread. A two-second monotonic deadline is included so a restrictive local quota does not turn a short positive control into an open-ended stress run. It deliberately makes no attempt to alter kernel schedstats controls, CPU affinity, cgroups or other process priorities.

The assertion is limited to positive advancement of the runtime field and nonnegative deltas. The runqueue-delay and dispatch values may be absent in practice or not advancing under the available accounting configuration; the check does not require positive wait or make a claim about active delay accounting. The synthetic tuple after the native read is a separate exact arithmetic test of monotonic handling and a regressed tuple. No process IDs or host resource inventory are printed by the fixture. Save as schedstat_interval.py.

Record from the local Linux 6.18.64 runner; the printed booleans are invariants from the executed trial. Raw nanoseconds are intentionally not embedded in this reproducibility transcript because they vary with host scheduling.

```python
from pathlib import Path
import time

def snapshot():
    values = Path("/proc/thread-self/schedstat").read_text().split()
    if len(values) != 3:
        raise RuntimeError("unexpected schedstat schema")
    return tuple(map(int, values))

def delta(before, after):
    d = tuple(b-a for a,b in zip(before,after))
    if any(x < 0 for x in d):
        raise ValueError("counter regression")
    return d

# Scope: this process's current thread, no other work.
a = snapshot()
start = time.thread_time_ns()
deadline = time.monotonic() + 2.0
while time.thread_time_ns() - start < 25_000_000:
    if time.monotonic() > deadline:
        raise TimeoutError("bounded fixture; CPU interval unavailable")
b = snapshot()
run, wait, slices = delta(a,b)
print("native runtime advanced:", run > 0)
print("native wait and dispatch counters nonnegative:", wait >= 0 and slices >= 0)
print("native zero delay interpreted as proof of no contention: False")
assert run > 0

# Synthetic independent interval with reset/identity controls.
synthetic = delta((80,20,3),(140,35,7))
print("modeled delta (runtime,wait,dispatch):", synthetic)
assert synthetic == (60,15,4)
try:
    delta((80,20,3),(10,0,1))
except ValueError:
    print("regression rejected: True")
else:
    raise AssertionError("reset accepted")
```

```console
$ python schedstat_interval.py
native runtime advanced: True
native wait and dispatch counters nonnegative: True
native zero delay interpreted as proof of no contention: False
modeled delta (runtime,wait,dispatch): (60, 15, 4)
regression rejected: True
```

If the interface is missing, a field layout differs or runtime fails to advance in a bounded CPU-positive control, report unsupported or incomplete accounting. The observed runtime check does not qualify wait accounting; require a separately authorized controlled runnable-wait probe before drawing negative conclusions from that field. In the local fixture the kernel's sched_schedstats sysctl was absent; no enablement was attempted. This is a limitation of the observed runtime environment, not evidence that every kernel with that pathname absent necessarily has inaccurate statistics. A decision to enable kernel statistics globally belongs to cluster change control and requires checking supported configuration, overhead and rollback with the exact image.

## Sample within a controlled allocation

Before collecting from a real job, use only owner-authorized test nodes and own processes; check the scheduler and cgroup policy, permitted CPU mask, resource and topology request, access restrictions on procfs and kernel accounting configuration. Do not infer access permission from root-looking container behavior. Do not change priorities or reserve resources outside approved allocations. Prefer instrumentation in the relevant process or a permitted collector tied to the allocation. For each observed worker, retain private metadata about worker role, process/thread generation and CPU affinity, synchronized trial phases, and the exact meaning of successful work. An independent sampling thread can perturb the same CPU pool being studied; measure this overhead against an otherwise identical baseline and select reasonable intervals.

A minimal read-only inspection on an authorized task (not executed on a production cluster) can use the following pattern, with an approved PID and TID selected by the caller:

```bash
task_dir="/proc/$PID/task/$TID"
cat "$task_dir/schedstat"
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' "$task_dir/status"
cat "$task_dir/stat"
```

Collect the actual task identity and start generation robustly, including processes whose command name contains spaces or parentheses; naive splitting on whitespace before the complete comm field has ended is unreliable. Do not publish the raw stat or task command metadata. Capture a monotonic timestamp for each collection, record potential jitter, and independently establish that the series is still attached to the same living task. If a thread exits between reads, mark the interval incomplete rather than borrowing another thread's sample. A process that creates and destroys many short-lived workers needs a suitable event- or job-scoped accounting method as well; a periodic per-task read can simply miss those lifetimes.

The application-side trial should include a known CPU runnable baseline and a bounded controlled contrast, such as approved workloads with two equal-priority compute workers assigned to an isolated test CPU versus one worker. Establish that the counter ordering and wait direction respond as expected on the target image. Do not run a stress or contention trial on shared production CPUs. Contrast a blocked-wait control using a bounded sleep or deliberate harmless application synchronization; the task should not accrue its entire elapsed wait as runqueue latency. Record whether the target exposes positive delay changes, and if not, explicitly label delay evidence unavailable. Keep the control distinct from measured application performance.

## Interpret interval patterns, not symptoms alone

Suppose a validation solver has an accepted communication timestep and a host CPU worker misses its progress target. If scheduler wait increases sharply for that thread while CPU runtime and valid progress fall, examine allowed CPUs, job step allocation overlap, process/thread binding, cgroup bandwidth limits, competing work and thermal or power conditions. This observation supports investigation of runnable CPU delay; it does not prove oversubscription or identify which competing process caused it. Compare with the job-scoped CPU pressure stall interval and throttling evidence. If high elapsed time accompanies low runtime and absent or stable wait while the delay instrumentation is qualified, examine synchronization, I/O, blocked status, device queues and application phase dependencies. MPI peers may appear blocked due to a single late rank, so collect the critical path rather than an average of every task.

For inference, use requests or tokens validated by the chosen output policy, not attempts, as the progress denominator. For scientific runs, count complete numerical steps that satisfy the correctness gate. Keep workload shape, threads, accelerator placement, software and input fixed between controls. Compare equal elapsed intervals in the same phase and avoid interpreting sums of worker times as job duration. Differences in counter epochs, task lifetimes, unsupported fields, overlong sample intervals or insufficient clock alignment should hold a diagnosis until corrected.

No production scheduler knobs need be modified merely to diagnose the issue. The read-only experiment is reversible by stopping its sampler and cleaning private scratch data. If test changes to binding, CPU allocation or sampler configuration are reviewed later, retain the previous job script and settings; compare a clean trial with identical inputs, restore the baseline after measurement, and verify the scientific or inference output again. Do not turn a kernel instrumentation change into a presumed optimization.

## References and related work

- Linux kernel 6.12: [scheduler statistics](https://www.kernel.org/doc/html/v6.12/scheduler/sched-stats.html) and [procfs](https://www.kernel.org/doc/html/v6.12/filesystems/proc.html).
- [HPC allocation CPU and I/O pressure qualification](/writing/hpc-cpu-io-pressure-stall-allocation-qualification/) and [perf counter multiplexing qualification](/writing/perf-counter-multiplexing-qualification/) explain complementary job-level pressure and hardware counter evidence.
