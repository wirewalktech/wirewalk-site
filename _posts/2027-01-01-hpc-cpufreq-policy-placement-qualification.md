---
layout: post
title: "Qualify CPU frequency policy boundaries before changing HPC node tuning"
seo_title: "Linux CPUFreq Policy Domains and HPC CPU Placement Qualification"
description: "Verify CPUFreq policy membership, observed frequency semantics, CPU binding and per-result performance before enabling a scheduler or node-wide frequency policy."
summary: "Test whether a CPU placement actually isolates frequency policy changes and whether the resulting tuning improves useful scientific work."
date: "2027-01-01T11:27:00-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/hpc-cpufreq-policy-placement-qualification/
tags: [HPC, Linux, CPU, NUMA, CPUFreq, Performance Engineering]
content_type: Technical guide
domain: CPU and memory infrastructure
---

A job requesting specific cores does not necessarily have exclusive control of the frequency-scaling hardware associated with those cores. A CPU frequency policy may span CPU IDs beyond a job's binding. A change intended to tune a simulation can therefore affect a different allocation, even if its CPU mask is disjoint. Physical package power and cooling can also couple jobs that have different software policy domains.

Start with the firmware and driver contract, not a universal recommendation to set every node to a performance governor. The [Linux 6.12 CPU performance scaling documentation](https://docs.kernel.org/6.12/admin-guide/pm/cpufreq.html), checked January 1, 2027, defines policy objects and their generic attributes. This article provides a staging method and a locally executed CPU-set arithmetic fixture. No physical CPU tuning, scientific runtime benchmark, or production frequency change was performed here.

## Inspect policy membership and observed semantics

The CPUFreq subsystem represents processors controlled by a shared performance-scaling interface using a policy object. Where the interface is available, record each policy's related CPUs (including offline members), affected online CPUs, selected driver, available algorithms and configured operating range. The governor name alone is not evidence of identical behavior across drivers.

These read-only commands target a Linux 6.12-compatible staging image. Some driver-specific fields may not be available; preserve the missing status.

```bash
uname -r
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
cat /sys/devices/system/cpu/online
for path in /sys/devices/system/cpu/cpufreq/policy*; do
  [ -d "$path" ] || continue
  printf '\n%s\n' "$path"
  for key in affected_cpus related_cpus scaling_driver scaling_governor \
    scaling_available_governors scaling_min_freq scaling_max_freq \
    cpuinfo_min_freq cpuinfo_max_freq scaling_cur_freq cpuinfo_cur_freq bios_limit
  do
    if [ -r "$path/$key" ]; then
      printf '%s: ' "$key"; cat "$path/$key"
    fi
  done
done
```

A requested or reported scaling frequency is not necessarily the actual physical frequency at a precise instant. The kernel's generic scaling_cur_freq field is often based on the latest requested P-state; hardware-backed cpuinfo_cur_freq may be absent. On some architectures drivers attempt a more accurate representation, so do not impose one interpretation on all systems. Compare measurements only under the documented meaning and units for the driver and image. CPU frequency numbers in these sysfs attributes are in kHz, not MHz.

Capture the actual rank's CPU mask. A job's requested sockets and cores alone are insufficient:

```bash
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' "/proc/$PID/status"
cat "/proc/$PID/cgroup"
```

PID must refer to the actual compute process in the correct namespace. For multi-threaded jobs, sample representative threads or use the runtime's own affinity report to confirm masks; a launcher binding is not a proof of worker placement.

## Identify when a policy can affect another allocation

Model online CPUs 0–7, with policy A covering 0–3 and policy B covering 4–7. Job X is bound to CPUs 0–1 and job Y to 2–3. Despite disjoint binding masks, both touch policy A. If job Z uses policy B, it is software-policy-disjoint in this model, though package power and thermal constraints may still couple its physical behavior.

The following small fixture checks the relationship using CPU-list parsing for simple comma-separated values and inclusive ranges, or space-delimited related/affected CPU lists. It rejects malformed ranges rather than silently expanding them. These are invented CPU IDs to verify the method, not a hardware inventory.

```python
def parse_cpu_list(raw):
    result = set()
    for item in raw.replace(",", " ").split():
        ends = item.split("-")
        if len(ends) not in (1, 2) or not all(x.isascii() and x.isdigit() for x in ends):
            raise ValueError("unsupported CPU list")
        lo, hi = int(ends[0]), int(ends[-1])
        if hi < lo or hi > 1_000_000:
            raise ValueError("invalid range")
        result.update(range(lo, hi+1))
    return result

policies = {"A": parse_cpu_list("0 1 2 3"),
            "B": parse_cpu_list("4-7")}
def touches(mask):
    return {p for p, cpus in policies.items() if cpus & mask}

x, y, z = map(parse_cpu_list, ("0-1", "2,3", "4-7"))
assert not x & y
assert touches(x) & touches(y) == {"A"}
assert not touches(x) & touches(z)
assert parse_cpu_list("0,2-4") == {0,2,3,4}
try:
    parse_cpu_list("5-2")
except ValueError:
    pass
else:
    raise AssertionError("reversed range accepted")
print("disjoint CPU assignments X/Y share policy A; X/Z do not")
```

Executed locally on January 1, 2027:

```text
disjoint CPU assignments X/Y share policy A; X/Z do not
```

The arithmetic checks an observed policy map only when fed genuine inventory. Do not treat CPUFreq policy independence as isolation from package-level power, memory bandwidth, boost opportunities or cooling capacity.

## Compare completed work at matched constraints

Use an exclusive staging node to establish a baseline before comparing coexistence. Record BIOS and kernel revision, scaling driver, online CPU set, scheduler placement, thread counts, NUMA layout, clock policy, available energy measurement domain and node temperature context. Select two representative scientific kernels: one substantially compute-bound and one constrained by memory traffic or communication. Use independent correctness tolerances at the application's accepted precision.

For each fixed-size workload:

1. Run the currently approved node policy several times from a controlled initial condition; record complete results, wall time and effective work count. Sample observed frequencies using the applicable driver interpretation and keep the cadence consistent.
2. Have the platform owner apply one alternative policy in a maintenance-approved staging window. Do not write sysfs attributes from a user job, modify firmware settings or defeat thermal limits. Snapshot the previous policy and driver-specific controls. The driver must actually support the candidate.
3. Repeat the same executable, binding, problem, thread count and placement. Alternate policy trials where practical to reduce temperature or background drift. Do not compare peak clock readback with a previous whole-run mean.
4. Repeat an approved coexistence pattern covering shared and distinct software policy domains. Record both jobs' valid completed results and elapsed times. If firmware or package power limits couple the jobs, that is part of the observed deployment behavior, not a failed CPU-set parser.
5. Where instrumentation covers a comparable domain, compute energy per completed valid result. Never claim whole-node joules from a CPU package sensor alone.
6. Restore the original policy using the site owner's procedure, re-read the policy files and rerun a known-answer baseline. Confirm that the restored setting applies to subsequent allocations. If a rollback is not demonstrated, do not admit the candidate configuration.

The tested cases require a recorded error tolerance, not just a lower runtime. For floating-point calculations, different parallel execution ordering can produce numerically different results; compare meaningful residuals or expected physical observables instead of requiring identical bytes where the application's validation does not justify that rule.

## Decision gates

| Outcome | Architecture or operational implication |
|---|---|
| Shared software policy across jobs | Per-job frequency tuning is not isolated; use an approved node-wide class or aligned exclusive allocation design. |
| Policies disjoint; concurrent performance still varies | Inspect package power, thermal behavior, memory bandwidth and contention; disjoint policy IDs alone do not guarantee physical isolation. |
| Reported clock changes but valid work per time does not | Frequency is not the limiting bottleneck for that workload. Do not adopt higher energy or operational cost without a benefit. |
| Validated results improve under equivalent service and energy constraints | Consider a separate reviewed workload/node class with measured benefit and tested rollback. |
| Policy data or observed clock semantics unavailable | Mark uncertainty and avoid claiming validated frequency behavior. |

CPU tuning is only one part of commissioning. Combine this procedure with [NUMA first-touch memory placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/), [CPU RAPL energy per valid result](/writing/hpc-cpu-rapl-energy-per-valid-result/) and the [PMU multiplexing qualification guide](/writing/perf-counter-multiplexing-qualification/). A frequency policy change is useful only when measured against accepted work, isolation constraints and sustainable operating conditions.
