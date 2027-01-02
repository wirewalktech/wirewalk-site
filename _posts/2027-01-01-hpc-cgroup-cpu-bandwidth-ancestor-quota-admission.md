---
layout: post
title: "Audit ancestor CPU bandwidth quotas before sizing HPC host workers"
seo_title: "Linux cgroup v2 CPU Bandwidth: Ancestor Quotas and Throttling Tests"
description: "Distinguish visible logical CPUs, hierarchical CPU-time ceilings, period exhaustion and measured accepted work before tuning HPC and GPU-host process concurrency."
summary: "Build an ancestor quota ledger and reconcile real throttling deltas without confusing allowed CPU IDs or quota ratios with guaranteed compute capacity."
date: "2027-01-01T21:31:39-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-cgroup-cpu-bandwidth-ancestor-quota-admission/
tags: [Linux, Cgroups, CPU, Scheduling, Throttling, HPC, AI Inference]
content_type: Technical guide
domain: HPC host architecture
reference_topics: [hardware, os-kernel, schedulers, ai-inference, benchmarking, reliability]
---

GPU-host data processing, MPI helpers, model-serving tokenization and CPU scientific jobs often infer a worker count from the number of CPUs visible to a process. That number is only an execution placement boundary. Linux CPU bandwidth control can impose a lower amount of CPU time over an accounting period, even when the process is able to run on many logical CPUs. An ancestor cgroup may introduce a limit that is not visible in a leaf's unlimited-looking quota. A large worker pool can consume the bandwidth allowance early and then stall, with undesirable consequences for pipeline continuity or tail latency.

This is a qualification for ordinary fair-scheduled Linux tasks on **Linux 6.12**, referencing the [cgroup v2 interface](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html) and [CFS bandwidth control documentation](https://docs.kernel.org/6.12/scheduler/sched-bwc.html). It targets CPU-time quotas rather than memory or I/O pressure, CPU frequency policy, SMT execution equivalence, or core placement. It is not a prescription to remove limits imposed by an administrator. The local process could not access a cgroup2 mount and therefore did not measure throttling; the arithmetic fixture is a nominal bandwidth model executed on CPU. The read-only host procedure and bounded representative worker test are for authorized staging.

## Identify both placement and time boundaries

Record the intended scheduler allocation, actual job process CPU affinity, effective cpuset and cgroup membership. A process with an affinity mask containing eight online logical CPUs might be able to operate anywhere within that mask; it does not own eight physical cores or have a guaranteed eight CPU-seconds per second. Hardware threading and system activity affect actual throughput even without a time quota.

The cgroup v2 `cpu.max` interface is a pair of values: maximum CPU time and period (microseconds for finite values). A setting of `250000 100000` describes a nominal bandwidth ratio of 2.5 logical CPU-time units per unit of wall time across the group's fair-scheduled work. It is not a fixed placement of two CPUs plus one half CPU, nor does it identify which workers receive time. A setting of `max` means no limit at **that level**, not that every ancestor and sibling is unconstrained. Root groups need not expose the same files as non-root groups. A missing field is not proof of unlimited bandwidth.

For accessible ancestors, form a nominal upper-bound ledger: take the smaller of allowed logical CPU count and finite bandwidth ratios. The actual per-process capacity may be smaller because an ancestor's bandwidth is shared across descendants, including siblings. Different period lengths, CPU-local quota slices, burst behavior, runnable demand, scheduler competition and time spent in other tasks can also change short-window execution behavior. A ratio computed from a visible hierarchy is an admission screen, not a promise of service.

## Model period exhaustion as an arithmetic bound

Consider an idealized group with eight visible logical CPUs, an unlimited leaf, a parent quota of 250,000 CPU microseconds per 100,000-microsecond period, and a grandparent with a larger quota. For an otherwise empty group with no bursts, assume all workers run at full speed from the same period boundary on distinct logical CPUs, draw from the same parent budget immediately and stop when it is exhausted. Under these simplifying assumptions, four workers together consume 250,000 CPU microseconds in 62,500 wall microseconds. Eight consume it in 31,250 wall microseconds. More workers in this made-up scenario change how quickly the budget is consumed, not how much aggregate accounted CPU time is available over the period.

The local arithmetic code illustrates that upper-bound reasoning. It does not simulate Linux scheduling, predict actual throttle intervals or measure workload throughput.

```python
from fractions import Fraction
def cap(s):
    q,p=s.split()
    if q=="max": return None
    return Fraction(int(q),int(p))
levels={"leaf":"max 100000","parent":"250000 100000","grandparent":"600000 100000"}
visible=8
ceil=min([Fraction(visible)]+[cap(s) for s in levels.values() if cap(s)!=None])
print(f"visible={visible}; nominal CPU-time ceiling={float(ceil):.3f} cores")
quota,period=250000,100000
for workers in (1,2,4,8):
    consume=min(period,Fraction(quota,workers))
    gap=period-consume
    print(f"workers={workers}: modeled run_us={float(consume):.1f}; wait_us={float(gap):.1f}")
assert ceil==Fraction(5,2)
assert quota/8 < period
```

Executed locally January 1, 2027 (ET):

```console
$ python quota_model.py
visible=8; nominal CPU-time ceiling=2.500 cores
workers=1: modeled run_us=100000.0; wait_us=0.0
workers=2: modeled run_us=100000.0; wait_us=0.0
workers=4: modeled run_us=62500.0; wait_us=37500.0
workers=8: modeled run_us=31250.0; wait_us=68750.0
```

The real bandwidth implementation transfers quota slices to CPU-local queues; bursts and residual runtime can change per-period behavior. An ancestor budget may already have been partially consumed by unrelated children. The modeled wait intervals should never be substituted for observed inference request stalls. The point is to make a reviewable hypothesis about worker sizing, then test that hypothesis at a stable workload and actual policy. The local environment had the following access limitation when checked; no host counters were derived from it.

```console
$ cat /proc/self/cgroup
0::/
$ grep " - cgroup2 " /proc/self/mountinfo
exit=1
$ test -r /sys/fs/cgroup/cpu.max
exit=1
```

## Collect an authorized read-only hierarchy ledger

Inside the intended staging job, identify the actual cgroup mount and mapping of the process's namespace-relative path before reading files. The process can be inside a cgroup namespace whose apparent root omits ancestors. Administrative tools may be needed to confirm the complete hierarchy. Do not mechanically join an unvalidated path from container output with a guessed host directory or request new privileged access from inside a job.

```bash
cat /proc/self/cgroup
grep ' - cgroup2 ' /proc/self/mountinfo
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' /proc/self/status
```

After an operator verifies the readable cgroup2 mount root and directory corresponding to the actual job (not a neighboring service), set CGROOT and CG to those existing paths. The following bounded read-only shell procedure traverses only that verified mounted hierarchy. Record process and hierarchy identity and timestamps for both snapshots. A namespace that hides ancestors still limits the conclusion: the visible minimum may overstate the actual envelope.

```bash
: "${CGROOT:?verified cgroup2 mount root}"
: "${CG:?verified actual job cgroup directory}"
root=$(realpath -e -- "$CGROOT") || exit 2
p=$(realpath -e -- "$CG") || exit 2
[ "$root" != "/" ] || exit 2
case "$p/" in "$root/"*) ;; *) echo outside-mounted-hierarchy; exit 2;; esac
date -u
while :; do
    printf '%s\n' "$p"
    for f in cpu.max cpu.max.burst cpu.stat cpuset.cpus.effective; do
        if [ -r "$p/$f" ]; then
            printf '%s:\n' "$f"; cat "$p/$f" || exit 2
        else
            printf '%s unavailable\n' "$f"
        fi
    done
    [ "$p" = "$root" ] && break
    p=$(dirname -- "$p")
done
```

Use a healthy representative isolated batch or serving allocation and take before/after snapshots bracketing the same workload interval. If accounting files are present, compute deltas for cumulative `usage_usec`, `nr_periods`, `nr_throttled` and `throttled_usec` within each cgroup. Keep separate rows per level; summing leaf and ancestor usage counts double-counted work. Reset, deletion/recreation or movement into another cgroup invalidates naive counter subtraction. Preserve the active quota and burst values in both snapshots.

The ratio of throttled periods to recorded bandwidth periods, when the denominator is nonzero, is a period-level diagnostic, not the percentage of requests delayed. Throttling time is also a scheduler accounting statistic, not directly a client-latency distribution. Parent counters include other child work, so increased parent throttling is not sufficient proof the specific job was at fault. Correlate the actual application timeline, scheduler policy and observed job counters, and cross-check CPU and I/O pressure separately when trying to diagnose a stall.

## Test useful worker populations under fixed policy

A safe test changes application concurrency within the allocation, not the cgroup settings. Hold the workload constant and compare the incumbent worker count with one or more administrator-approved alternatives. For example, a short bounded local CPU-only test can process the same integer range in independent partitions, verify a known result, and include process startup in the elapsed time. A production test should instead use an actual representative preprocessing or solver phase with correct results.

```python
import os,time
from concurrent.futures import ProcessPoolExecutor
N=2_000_000
def work(bounds):
    a,b=bounds
    return sum(i%97 for i in range(a,b))
if __name__=="__main__":
    workers=int(os.environ["WORKERS"])
    assert 1<=workers<=min(8,len(os.sched_getaffinity(0)))
    partitions=[(i*N//workers,(i+1)*N//workers) for i in range(workers)]
    blocks,tail=divmod(N,97)
    expected=blocks*96*97//2+tail*(tail-1)//2
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        total=sum(pool.map(work,partitions))
    elapsed=time.monotonic()-start
    assert total==expected
    print(f"workers={workers} items={N} checksum={total} elapsed_s={elapsed:.6f}")
```

This is an unexecuted staging recipe. Use it only with the explicit worker count allowed by the scheduler/operator, and sample cgroup counters around it. The affinity assertion prevents one obvious mismatch, not a full quota admission check. Keep test repetitions sufficiently long and bounded to cover meaningful periods; a subperiod run can end before quotas matter. Do not compare a tiny process-launch-dominated calculation to warmed worker throughput as if they were equivalent. For the actual application, measure cold start, steady work, per-phase time, valid outputs and latency or progress over the declared time window. Keep other thread pools and affinities constant unless they are part of the declared candidate.

If more workers leave useful throughput unchanged but increase throttle activity and accelerator idle or tail delays, reduce runnable concurrency within the approved envelope. If throughput falls without matching quota evidence, investigate other limits rather than assuming every performance loss is bandwidth throttling. Reserve enough capacity for launch, control and communication threads as part of the real application test. More CPUs in an affinity mask or a larger nominal share is not by itself a successful procurement result.

Promote only when the verified hierarchy or documented limitations, actual worker placement, observed counters and accepted task outcomes support the configuration. Roll back by restoring the previously accepted process/thread count in a replacement job, not by rewriting `cpu.max`, disabling controls or bypassing scheduler policy. If limits are unexpectedly inconsistent with the purchased allocation, send the bounded evidence to the scheduler/platform owner for authorized reconciliation.

See [effective cpuset placement acceptance](/writing/hpc-cgroup-cpuset-effective-placement-acceptance/), [CPU and I/O pressure triage](/writing/hpc-cpu-io-pressure-stall-allocation-qualification/), and [Slurm efficiency accounting traps](/writing/slurm-efficiency-accounting-traps/).
