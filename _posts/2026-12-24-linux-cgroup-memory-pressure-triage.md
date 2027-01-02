---
layout: post
title: "Diagnose Linux service latency with cgroup v2 memory pressure"
seo_title: "Linux cgroup v2 Memory Pressure: PSI, memory.high and OOM Triage"
description: "Distinguish Linux service memory reclaim from OOM failures and ordinary cache usage using cgroup v2 pressure, local event deltas and a runnable read-only Python tool."
summary: "A systemd service triage procedure that compares memory event deltas and PSI stall time over a stable cgroup generation, with a downloadable offline fixture."
date: "2026-12-24T07:55:00-05:00"
category: "Enterprise IT"
author: "Wirewalk Engineering"
author_url: /writing/
permalink: /writing/linux-cgroup-memory-pressure-triage/
tags: [Linux, systemd, cgroup v2, Memory, Observability, SRE]
series: "Enterprise infrastructure and security"
content_type: Technical runbook
domain: Enterprise Linux
---

A service can take longer to answer requests without ever being killed for using too much memory. Its cgroup may be forced into reclaim when it crosses a configured high boundary, even when the host has free RAM. Equally, a service using substantial file cache can have a large memory footprint without problematic stalls. These cases require different operational responses.

This is a read-only diagnostic approach for a Linux service running under systemd on the unified cgroup v2 hierarchy. It applies to databases, application servers, build workers and research gateways. The goal is to distinguish evidence of resource contention from a utilization graph, not to prescribe universal memory limits.

## 1. Know which number answers which question

Use the documented [Linux 6.12 cgroup v2 memory interface](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html#memory) and [PSI interface](https://docs.kernel.org/6.12/accounting/psi.html). Verify the installed kernel and distribution's own documentation before applying the procedure; older kernels, alternate mounts, or configurations may lack files.

| File | What the observation establishes |
| --- | --- |
| `memory.current` | Present charged footprint of the group and its descendants, including important allocations beyond process RSS. Not the peak during an interval. |
| `memory.high` | Reclaim/throttling boundary, not a guaranteed reservation; usage can temporarily exceed it. |
| `memory.max` | Hard accounting boundary; failure to reclaim beneath it can cause a cgroup OOM. |
| `memory.events.local` | Cumulative events attributable to this group; not its descendants. |
| `memory.events` | Hierarchical event counters for the subtree, under normal hierarchical accounting. |
| `memory.pressure` | Time-based contention for tasks in this group. The `some` series tracks partial stalls; `full` tracks periods when all non-idle tasks are stalled together. |
| `memory.stat` | Keyed breakdown and reclaim-related accounting; inspect anonymous, file and swap/reclaim-related fields that exist on the installed kernel. |

A growing `high` counter is evidence of enforced reclaim associated with a high boundary; it is not a duration or number of failed requests. A growing `oom_kill` counter indicates OOM-killed processes belonging to the scope, not necessarily one incident, an exact timestamp or an explanation of the initiating resource constraint. A high boundary is different from the OOM boundary.

<figure class="lab-figure"><img src="/assets/diagrams/linux-cgroup-memory-pressure-triage.svg" alt="A bar of charged memory crossing memory.high, where tasks are throttled into reclaim, and reaching memory.max, where a failed reclaim leads to OOM events." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>memory.high and memory.max.</strong> Read left to right as memory.current grows; the highlighted band is where a service gets slow without being killed.</figcaption></figure>

In PSI, `avg10`, `avg60` and `avg300` are rolling trends. For a custom interval, compute the difference between cumulative `total` samples in microseconds and divide by elapsed wall time in the same units. Multiply by 100 to express it as a percentage. Do not add `some` and `full`; the latter describes a subset of stalls. Do not infer the percentage of individual requests delayed from these fractions.

**Where PSI came from.** Johannes Weiner developed PSI at Facebook. The [cover letter of the August 28, 2018 patch revision](https://lore.kernel.org/all/20180828205625.GA14030@cmpxchg.org/T/) describes the failure this article is about. With fast flash, reclaim could always find some clean cache to drop, so the OOM killer never fired, even while tasks spent 90% of their time thrashing the cache pages of their own executables. The letter says such hosts could be lost until a hard reset. The first use the letter lists was a proof-of-concept Python script of under 100 lines that watched memory pressure and killed work early. It says that code was later extended and deployed more widely, and links [oomd](https://github.com/facebookincubator/oomd).

### Try it on your own system

The host-wide file `/proc/pressure/memory` has the same format as a cgroup's `memory.pressure`, so you can practice the delta arithmetic before picking a service. This reads the cumulative `some` stall time twice, about ten seconds apart, and prints the stalled share of the interval. It reads one file and changes nothing.

```bash
read_some() { awk '$1=="some" {split($5,t,"="); print t[2]}' /proc/pressure/memory; }
a=$(read_some); sleep 10; b=$(read_some)
awk -v a="$a" -v b="$b" 'BEGIN {printf "some: %d us stalled in 10 s = %.3f%%\n", b-a, (b-a)/10e6*100}'
```

Run in an idle editorial workspace on a 6.18 kernel, it printed:

```console
some: 0 us stalled in 10 s = 0.000%
```

Run it again while the host is reclaiming and the number moves. `sleep 10` is only roughly ten seconds, which is fine for practice; for evidence, use measured elapsed time as the tool below does.

## 2. Find the exact service and scope

Start from an approved diagnostic host, not the root group of an unrelated container or a scheduler subtree. The examples below are read-only collection commands for a conventional host with `/sys/fs/cgroup` mounted as cgroup v2, PSI enabled and readable service files. Substitute an actual authorized service. No output is supplied for these live-service commands because a target service has not been examined.

```bash
unit=YOUR-APP.service
uname -r
systemctl --version
stat -fc %T /sys/fs/cgroup
systemctl show --property=ActiveState,ControlGroup,InvocationID,MemoryHigh,MemoryMax \
    -- "$unit"
```

The filesystem type should be `cgroup2fs`; confirm the unit is active and has a non-root control-group path. [systemctl v260](https://www.freedesktop.org/software/systemd/man/260/systemctl.html) documents property inspection. The [systemd D-Bus unit interface](https://www.freedesktop.org/software/systemd/man/260/org.freedesktop.systemd1.html) describes control-group and invocation identifiers. If these are unavailable, do not guess a path or use stale records. Confirm effective parent-slice limits as well: inspecting a leaf alone cannot rule out constraints at a parent.

For a confirmed service path, read the relevant files and repeat during the latency window. This is diagnostic, not a change to production memory policy.

```bash
cg=$(systemctl show --property=ControlGroup --value -- "$unit")
if [[ "$cg" == /* && "$cg" != / && -d "/sys/fs/cgroup$cg" ]]; then
    for file in memory.current memory.high memory.max memory.events.local \
                memory.events memory.pressure memory.stat; do
        printf '\n%s\n' "$file"
        cat "/sys/fs/cgroup$cg/$file"
    done
fi
```

Missing or unreadable files are incomplete coverage, not zero pressure. If the cgroup v2 mount uses the `memory_localevents` option, `memory.events` no longer includes descendant events as assumed by this procedure. Confirm the mount options using `findmnt -n -o OPTIONS -T /sys/fs/cgroup` before comparing local and hierarchical deltas. Use the same host, boot and cgroup lifetime at both timestamps.

## 3. Collect a bounded sampling window

Download the [read-only snapshot and comparison utility](/assets/lab-tools/cgroup-memory-window.py). It uses the Python standard library. The collector accepts a non-root directory below the standard cgroup mount point, reads the files, and writes a JSON document to stdout. The operator supplies the service invocation identifier as the generation token. This token, boot ID, cgroup path and inode/device are checked across captures.

Before collection, check the unit identity again. The following Bash procedure records the invocation before each capture, confirms it afterward, and stores both snapshots in a private temporary directory. Set the interval to cover the relevant request-latency window and record corresponding wall-clock times and application metrics separately. The script reports elapsed time using a monotonic clock, rather than differences between wall-clock timestamps. Its live snapshot mode is documented but was not exercised in this editorial environment because the cgroup filesystem was unavailable.

```bash
# Start in the directory containing the downloaded cgroup-memory-window.py.
(
    set -eu
    unit=YOUR-APP.service
    script=$(realpath cgroup-memory-window.py)
    umask 077
    evidence=$(mktemp -d)
    [[ $(stat -fc %T /sys/fs/cgroup) == cgroup2fs ]]
    mountopts=$(findmnt -n -o OPTIONS -T /sys/fs/cgroup)
    [[ ",$mountopts," != *,memory_localevents,* ]]

    capture() {
        local target=$1 group generation
        group=$(systemctl show --property=ControlGroup --value -- "$unit")
        generation=$(systemctl show --property=InvocationID --value -- "$unit")
        [[ "$group" == /* && "$group" != / ]]
        [[ "$generation" =~ ^[[:xdigit:]]{32}$ &&
           "$generation" != 00000000000000000000000000000000 ]]
        python3 "$script" snapshot "/sys/fs/cgroup$group" \
            --generation "$generation" > "$target.tmp"
        [[ $(systemctl show --property=ControlGroup --value -- "$unit") == "$group" ]]
        [[ $(systemctl show --property=InvocationID --value -- "$unit") == "$generation" ]]
        mv -- "$target.tmp" "$target"
    }

    capture "$evidence/start.json"
    sleep 30
    capture "$evidence/end.json"
    python3 "$script" compare "$evidence/start.json" "$evidence/end.json"
    printf 'Evidence directory: %s\n' "$evidence"
)
```

The collector samples several files sequentially, not atomically. The timestamp is the approximate midpoint of the PSI file read. The comparator refuses a decreasing counter, changed identity, changed visible limits, implausible pressure fraction, or capture duration greater than 1% of the interval. That 1% is a local screening choice, not a kernel requirement. Parent limits or intermediate limit changes can still be missed; preserve surrounding configuration history. A restarted unit, reboot, migrated process group, or counter reset needs a new evidence window. The checks are safeguards, not proof that every read was simultaneous.

Download [synthetic start](/assets/lab-tools/cgroup-memory-start.json), [end](/assets/lab-tools/cgroup-memory-end.json) and [restarted](/assets/lab-tools/cgroup-memory-restarted.json) snapshots to try the comparator without a Linux cgroup. The following command and output were captured using Python 3.12.16 in the editorial workspace on December 24, 2026, against constructed fixture values. The numbers do not describe an actual service or benchmark.

```console
$ python3 cgroup-memory-window.py compare cgroup-memory-start.json cgroup-memory-end.json
window_s=30.000
current_bytes=3900000000 -> 3800000000
memory.high=4000000000 memory.max=6000000000
pressure some=20.000% full=5.000%
local low=0 high=30 max=0 oom=0 oom_kill=0
tree low=0 high=35 max=0 oom=0 oom_kill=0
$ python3 cgroup-memory-window.py compare cgroup-memory-end.json cgroup-memory-restarted.json
INVALID: identity changed: generation
$ echo $?
2
```

Here the footprint ends lower than it began, yet the 30-second fixture contains 6 seconds of partial memory stall and 1.5 seconds of full stall. The hierarchical high-event delta differs from the local delta, illustrating the danger of treating a service subtree as one leaf. There are no observed OOM-kill increments. A lower ending footprint does not negate the earlier stalls. This is a calculation exercise; no real service was stressed.

## 4. Correlate before acting

| Observed pattern in matching windows | Next diagnostic question |
| --- | --- |
| PSI rises and the local high-counter increases | Is the service routinely constrained by its high boundary? Is reclaim coincident with request tails, or is the policy working as designed? |
| PSI rises but local high does not | Look at descendants and ancestors, global memory pressure, reclaim, swap behavior and workload changes. A local counter alone cannot rule out competing workloads. |
| OOM counters or killed-process counts increase | Identify affected process lifetimes and kernel/service logs within the same wall-clock window. Check service restarts and whether application state was recovered. |
| Footprint rises but PSI stays low | Inspect memory composition and request health. File cache is not automatically a leak. Use longer windows and trends before drawing a conclusion. |
| Request tails worsen without corresponding memory pressure | Investigate CPU contention, I/O latency, locks, dependency latency, queue depth, application GC or connection-pool exhaustion. |

Treat these as diagnostic hypotheses. Align the PSI windows with accepted requests, p95/p99 latency, errors, restart count and traffic mix, and compare against a healthy interval at a matched offered load. A quiet service can have low stall percentages while missing a dependency failure. Host or container PSI observability does not establish service causality without the application evidence.

Systemd's [v260 resource-control documentation](https://www.freedesktop.org/software/systemd/man/260/systemd.resource-control.html) distinguishes `MemoryHigh=` for reclaim-oriented control from `MemoryMax=` as the final containment boundary. Avoid raising either indiscriminately; that can move the problem into a shared parent or neighboring tenants. Any proposed policy change belongs in a designated canary with a documented prior configuration, unchanged offered load, predeclared quality and tail-latency gates, and sufficient headroom. An approved change owner must retain the rollback path. This diagnostic does not change settings, require elevated write access or intentionally trigger OOM.

For scheduler-managed tasks, collect the job-specific accounting and restart evidence as well; see [Slurm job failure triage](/writing/slurm-job-failure-memory-exit-code-debugging/). If exporting per-service pressure metrics, monitor collector health independently; [the Prometheus textfile collector article](/writing/prometheus-textfile-collector-silent-rejection/) explains how a malformed metric can hide valid series. Treat missing telemetry as missing, never as a healthy zero.

Related engineering method: [Qualify cgroup memory.low and memory.min across HPC job hierarchies before protecting critical workers](/writing/hpc-cgroup-memory-protection-hierarchy-qualification/).
