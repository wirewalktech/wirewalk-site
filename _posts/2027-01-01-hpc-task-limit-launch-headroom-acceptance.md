---
layout: post
title: "Qualify Linux task-count headroom before admitting large HPC launches"
seo_title: "Linux cgroup PID Limits: HPC Thread and Rank Launch Acceptance"
description: "Distinguish task limits from memory exhaustion and validate hierarchical cgroup headroom for MPI ranks, worker threads and launcher processes."
summary: "Use per-cgroup task counts, ancestor limits and clean shutdown evidence to diagnose launch failures that CPU and memory sizing alone cannot explain."
date: "2027-01-01T11:27:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/hpc-task-limit-launch-headroom-acceptance/
tags: [HPC, Linux, cgroup v2, MPI, Scheduler, Reliability]
content_type: Technical guide
domain: Workload orchestration
---

An ensemble can launch its MPI processes successfully, load its math library, and then fail at the first parallel region. A resource limit can make the next thread creation fail even though the node has spare cores and memory. Repeatedly increasing the memory request or changing the fabric provider may do nothing for this class of failure. Qualify concurrent kernel task counts as a separate admission dimension.

This procedure uses the [Linux 6.12 cgroup v2 PID-controller documentation](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html#pid) and [systemd 257 resource-control reference](https://www.freedesktop.org/software/systemd/man/257/systemd.resource-control.html), checked January 1, 2027. The commands target a site-authorized non-production scheduler test allocation. No actual MPI launch or cgroup-control change was executed for this article. The bounded arithmetic fixture below was executed locally.

## Count tasks rather than process names

The PID controller counts individual kernel tasks, including separately created threads, and applies constraints along the cgroup hierarchy. Admission through one step's limit does not establish admission through its enclosing job, service or slice. A creation that violates the controller's policy can fail with EAGAIN. The same error can also result from other system or user limits, so an error string alone is not evidence.

The important flat counters are current usage and the configured limit. Where available, peak usage and the event counter provide evidence that can survive a brief launch burst; distinguish hierarchical and local events using the installed kernel and mount options. Systemd's TasksMax controls a PID limit for the unit. Its EffectiveTasksMax property and the kernel's files aid diagnosis, but the effective headroom at a parent varies as siblings consume resources.

In an authorized allocation, record the actual launching rank's and worker's cgroup path, not the submit shell's. The following read-only collection assumes a host cgroup v2 mount and a confirmed full process ID visible in that namespace:

```bash
uname -r
findmnt -t cgroup2
cat "/proc/$PID/cgroup"
grep -E '^(Threads|Cpus_allowed_list):' "/proc/$PID/status"
grep -i 'max processes' "/proc/$PID/limits"
```

Set CG to the real directory containing that process after reconciling the cgroup mount root, name and namespace. Inspect its ancestors, ending at the confirmed cgroup mount:

```bash
p="$CG"
while :; do
  printf '\n%s\n' "$p"
  for key in pids.current pids.max pids.peak pids.events pids.events.local
  do
    if [ -r "$p/$key" ]; then
      printf '%s: ' "$key"; cat "$p/$key"
    fi
  done
  [ "$p" = "$CGROOT" ] && break
  next=$(dirname "$p")
  [ "$next" = "$p" ] && break
  p="$next"
done
```

CGROOT must be the actual unified mount point and CG a directory beneath it, not a guessed path. Collect privileged service details only within the operator's agreed diagnostic scope. On systemd 257, a service owner can also inspect its known unit without changing it:

```bash
systemctl show "$UNIT" -p ControlGroup -p TasksCurrent -p TasksMax -p EffectiveTasksMax
```

Older kernels or different delegation patterns may lack some file or property. Mark unavailable evidence as such instead of translating it to zero.

## Plan simultaneous startup, not steady-state averages

Budget each rank's main and worker threads as one combined per-rank total, plus management and communication helpers that might run outside those processes. Include the overlap of previous step shutdown and new step startup if permitted by the job architecture. Consider the enclosing job's concurrent ensemble members and site-owned services in relevant parent cgroups.

For a modeled 32-rank launch, suppose each rank reaches eight total tasks including its main thread, the launcher and helpers add 18 tasks, and a previous stage retains 14 tasks at overlap. The extra demand is 288 tasks. This is synthetic sizing, not measured MPI behavior.

The following standard-library fixture shows why the remaining headroom is not the leaf limit itself. A negative value is clamped to zero rather than promising new tasks.

```python
def headroom(rows):
    finite = [max(0, cap - used) for cap, used in rows if cap is not None]
    return min(finite) if finite else None

demand = 32 * 8 + 18 + 14
leaf = (512, 48)
parent = (700, 450)
assert demand == 288
assert headroom([leaf, parent]) == 250
assert headroom([leaf, (700, 300)]) == 400
assert headroom([(512, 600)]) == 0
assert headroom([(None, 200)]) is None
assert demand > headroom([leaf, parent])
print("hierarchical headroom: 250 tasks; planned additional demand: 288; reject")
```

Executed locally on January 1, 2027:

```text
hierarchical headroom: 250 tasks; planned additional demand: 288; reject
```

The second scenario in the assertions has space for the additional work at the sampled instant. That is an admission calculation, not a reservation; other tasks can still arrive. An all-unlimited chain means only that this controller contributes no finite recorded cap, not that the host has infinite task capacity.

## Commission one representative launch and one recovery

On a disposable test node in the staging partition, use the same launcher, rank count, threading library, environment and bound CPU layout intended for production. Start with a small approved rank count and a workload that verifies a known correct result independently of performance.

1. Before launch, record all applicable PID limits and event counts, scoped process limits and available memory. Capture the baseline with unrelated workload removed or clearly identified.
2. At startup, sample each affected cgroup during rank creation, first threaded kernel, and communication setup. Record the sum of visible per-process thread counts where allowed. A peak file can reveal a spike missed by periodic samples.
3. At full approved test scale, verify all expected ranks appear, all complete the known-answer workload, and the job reaches its expected exit status. Compare event deltas only within the same cgroup lifetime. A destroyed and recreated step may reset what appears to be its history.
4. End the test normally; confirm cleanup of tasks and that the next identical launch starts and finishes. If testing abnormal termination is required, use only a scheduler-controlled disposable allocation, not a host-level process killer.
5. Repeat in a controlled coexistence scenario representing the permitted simultaneous jobs. Establish headroom and successful completion at both individual and shared ancestor boundaries.

Do not make a real job fail on a shared cluster to prove a limit. A low-limit negative control needs a disposable delegated cgroup and owner-approved bounds. Do not write pids.max in scheduler- or systemd-owned directories. If a quota change is necessary, use the documented policy owner, snapshot the previous configuration, change one staging unit or job policy and ensure new allocation creation applies it. Restore the original policy and restart or re-create only the staging resources under the agreed change procedure.

## Decide which explanation is supported

| Evidence | Next action |
|---|---|
| PID-controller max-event delta coincides with failed task creation | Inspect the limiting ancestor and actual rank/thread count; reconcile policy. |
| No observed event delta, process-limit margin inadequate | Investigate the process's user limits and applicable host restrictions; do not assume PID-controller cause. |
| Adequate headroom and no limit evidence, but workers disappear | Collect scheduler exit and memory-controller evidence; diagnose loader, communication or application error separately. |
| All ranks appear and first region completes, but performance regresses | Investigate oversubscription or locality rather than simply increasing PID capacity. |
| Tasks remain after job completion | Preserve owned process and step evidence and withhold admission pending cleanup; do not kill arbitrary processes. |

Separate quota from placement: larger PID capacity does not provide additional cores, and a tightly bound workload can launch more threads than useful. Pair this check with [Slurm CPU, memory and GPU isolation](/writing/slurm-cgroup-v2-gpu-isolation-validation/) and the [OpenMP placement and oversubscription procedure](/writing/openmp-thread-placement-oversubscription-acceptance/). For step completion diagnosis, use the [scheduler memory and exit-code guide](/writing/slurm-job-failure-memory-exit-code-debugging/).

Accept a configuration only after the evidence covers the startup peak, normal and approved abnormal cleanup, and successful work on the next allocation. There is no universal correct tasks-per-rank margin: the runtime and workload determine it.
