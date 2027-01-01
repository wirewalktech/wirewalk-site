---
layout: post
title: "Qualify Linux resctrl memory-bandwidth isolation on shared HPC nodes"
seo_title: "Linux resctrl MBA and MBM: HPC memory-bandwidth isolation testing"
description: "Test resctrl memory bandwidth monitoring and allocation against validated workload results, NUMA placement, hardware scope and tail latency."
summary: "Distinguish monitored memory traffic, configured bandwidth controls and actual useful-work isolation before accepting shared-node policy."
date: "2027-01-01T15:28:37-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/qualify-linux-resctrl-memory-bandwidth-isolation/
tags: [HPC, NUMA, Linux, Memory bandwidth, resctrl]
content_type: Technical guide
domain: CPU and memory infrastructure
---

Sharing CPU cores is not the only source of interference in HPC nodes. A streaming workload can contend with another application for memory bandwidth on its physical memory domains. Hardware-assisted resource controls may reduce some interference, but the configured control value is not itself a measured application service level. Qualify the exact processor, kernel and intended job placement, not a generic throttle percentage.

This procedure uses the upstream [Linux 6.12 resctrl documentation](https://docs.kernel.org/6.12/arch/x86/resctrl.html). Availability differs by processor, platform firmware, kernel build, resource mode and existing system policy. No hardware allocation or kernel policy was changed by Wirewalk.

## 1. Inspect the existing resource model

On an already authorized laboratory node, inspect existing mounts and the documented feature files. The commands below are read-only, with no automatic mounting or kernel configuration.

```bash
uname -r
findmnt -t resctrl -o TARGET,OPTIONS
lscpu
numactl --hardware

R=/sys/fs/resctrl
if [ -r "$R/info/L3_MON/mon_features" ]; then
    cat "$R/info/L3_MON/mon_features"
fi
for p in min_bandwidth bandwidth_gran thread_throttle_mode; do
    f="$R/info/MB/$p"
    [ ! -r "$f" ] || cat "$f"
done
```

Confirm the actual mount target and options before using these paths. If a mount or control is absent, report the feature unavailable rather than trying to enable it. On Linux 6.12 upstream documents Memory Bandwidth Allocation (MBA) and Memory Bandwidth Monitoring (MBM), including platform-dependent controls and monitoring events. The percentage-based hardware control is distinct from the optional software controller mounted with `mba_MBps`, which uses MiB/s values. The interface documents bandwidth granularity and minimum bandwidth, and where supported, the way SMT threads influence throttling.

Agree on which control and monitor domains correspond to the actual socket, cache, CPUs and memory placement. Preserve topology, SMT policy, core affinity, memory binding, page size, firmware, frequency policy, kernel and mount mode. Do not assume throttle scope equals reporting scope, or that a percentage implies a fixed GB/s target.

## 2. Measure interference before attempting to limit it

Specify a correctness-checking victim workload, e.g. repeated fixed-size sparse solves with residual checks and a declared convergence threshold. Choose a bounded complementary streaming workload on separately assigned CPUs, with arrays larger than the relevant cache hierarchy and private data. Predeclare resource allocation and stop conditions. Run only in an approved allocation on an isolated laboratory node with administrative coordination. Compare:

1. Victim alone at its fixed placement.
2. Victim plus co-run aggressor, with existing policy unchanged.
3. Victim plus identical aggressor, with a specific supported resctrl bandwidth allocation policy.

Repeat complete trials in randomized or alternated blocks, controlling the initial data, input size, cache-warmup regime and clock/thermal state. Use the same validity threshold in every trial. Capture the completed-work time or rate and tail latency across accepted jobs, and record each aggressor's useful work and checks as well as the victim's. Multiple simultaneous changes make a pass impossible to attribute.

For trial 3, have the designated administrator create the approved isolated control/monitor assignments, verify membership and schemata, and restore previous configuration afterwards. Capture the original assigned group and compatible schema in the change record before altering anything. Do not remount resctrl, modify root-group settings, change platform firmware, or move unrelated tasks as part of this test.

## 3. Read counts that correspond to the actual workload

In an existing authorized monitor/control group, check that `mbm_total_bytes` and, if supported, `mbm_local_bytes` are present. Linux 6.12 documents per-monitoring-domain files under the group's `mon_data/mon_L3_<domain>` directories. A read-only inventory:

```bash
G=/sys/fs/resctrl/approved-test-group
[ -d "$G/mon_data" ] || exit 1
find "$G/mon_data" -type f \( -name mbm_total_bytes -o -name mbm_local_bytes \) -print
```

Use a monotonic timestamp for each reading; track the same group and domain across samples. Reject unavailable, reset, overflow-ambiguous or nonmatching samples. Linux 6.12 documents monitoring configuration that can reset counts and yield an unavailable next reading, so changes to such configuration cannot occur inside consistent sample pairs. Do not sum overlapping control and monitor groups or subtract events with incompatible filter definitions. Use the same documented monitoring event semantics across trials.

A local arithmetic fixture uses synthetic counters, with byte deltas per domain over two seconds:

```python
from math import isfinite
def rate_mib(a,b,seconds):
    if (not isinstance(a,int) or not isinstance(b,int)
            or not isfinite(seconds) or seconds<=0
            or a<0 or b<a):
        raise ValueError("missing, reset or incomparable sample")
    return (b-a)/(2**20*seconds)
m0 = rate_mib(1000*2**20,1600*2**20,2)
m1 = rate_mib(2000*2**20,2400*2**20,2)
assert m0==300 and m1==200
for a,b in [(5,4),(5,"Unavailable")]:
    try: rate_mib(a,b,1)
    except ValueError: pass
    else: raise AssertionError("invalid sample accepted")
```

Wirewalk executed the fixture locally with Python 3.12.16, January 1, 2027. The domain rates were 300 and 200 MiB/s and their synthetic nonoverlapping sum was 500 MiB/s. Reset and unavailable samples were rejected. This does not measure actual DRAM bandwidth; aggregation is only defensible where monitoring domains and group membership are nonoverlapping and comparable.

## 4. Policy decision

Predefine an acceptable victim median and high-percentile completion time, a minimum aggressor useful-work rate and an overall node productivity threshold, all conditioned on correct results. Compare the unrestricted shared case and controlled shared case to each other and the victim-alone baseline. Include policy repeatability, memory traffic evidence and locality checks. If the victim improves but aggressor output collapses, assess whether dedicated allocations offer a better total result. If results drift after thermal stabilization or the scheduler places new work outside the intended physical domains, reject that control policy.

Restore the recorded original assignments under administrator supervision; verify the original configuration and repeat the baseline. Preserve evidence for each hardware family and software version. If resctrl is unsupported or incompatible with the operational scheduler, keep isolated allocation as a candidate, not an assumed solution.

See [CPU frequency policy qualification](/writing/hpc-cpufreq-policy-placement-qualification/) and the [engineering field library](/guides/engineering-field-library/) for complementary CPU topology and acceptance checks.
