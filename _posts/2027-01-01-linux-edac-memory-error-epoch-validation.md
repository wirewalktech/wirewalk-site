---
layout: post
title: "Qualify HPC host memory reliability with EDAC counter epochs and DIMM localization"
seo_title: Linux EDAC ECC Memory Error Counters for HPC Node Acceptance
description: Audit Linux 6.12 EDAC corrected and uncorrected memory error counters, reset epochs and DIMM location before accepting an HPC or GPU-host node.
summary: A reliability acceptance procedure prevents counter resets, missing telemetry and duplicated hierarchy totals from hiding a failing memory channel.
date: "2027-01-01T15:28:37-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/linux-edac-memory-error-epoch-validation/
tags: [Linux, EDAC, ECC, RAS, Memory, HPC Acceptance]
content_type: Technical guide
domain: HPC host reliability
reference_topics: [hardware, os-kernel, reliability, observability, benchmarking]
---

ECC reporting is a quality gate for a scientific computing node, not a substitute for scientific correctness. A corrected host-memory error may allow a job to finish, but an emerging concentration of such events in one memory channel can change the economics of deploying thousands of nodes. Conversely, a count of zero on a machine without a matching error-reporting driver is not evidence of a healthy DIMM.

This procedure uses Linux 6.12's [RAS administration documentation](https://docs.kernel.org/6.12/admin-guide/RAS/main.html) and [EDAC device model](https://docs.kernel.org/6.12/driver-api/edac.html). It is a documented read-only host procedure with a synthetic arithmetic fixture executed locally; no DIMM, physical cluster, memory test or fault injection was performed. This is specifically about host memory, rather than accelerator ECC counters or PCIe AER.

## Decide what is actually observable

Collect the exact kernel release, platform SKU, BIOS/UEFI and memory configuration, EDAC driver coverage, firmware ownership of error reporting and whether a vendor-supported event path is available. Preserve this evidence at acceptance and following changes to firmware, memory population, kernel or processor stepping.

The kernel documentation describes EDAC memory controllers and DIMM or rank groups under sysfs. The driver may identify errors down to a hardware location or only to a memory-controller level. A lockstep or interleaved configuration can make a single physical FRU ambiguous. Do not translate a logical channel into a motherboard slot solely by reading its integer index.

Use the vendor's supported physical slot mapping, such as an inventory report associated with the installed board and firmware. Record the correspondence rather than modifying driver labels as an acceptance shortcut. A missing label, location or counter is a coverage issue to resolve, not a zero.

## Capture read-only evidence before and after an approved run

On a dedicated qualification node, use existing authorized access to record the following. These commands are proposed for the target, not evidence captured from a deployed cluster.

```bash
uname -r
date -u +%FT%TZ
cat /proc/sys/kernel/random/boot_id
for mc in /sys/devices/system/edac/mc/mc[0-9]*; do
  [ -d "$mc" ] || continue
  printf '%s\n' "$mc"
  for f in mc_name seconds_since_reset ce_count ue_count \
           ce_noinfo_count ue_noinfo_count; do
    if [ -r "$mc/$f" ]; then
      printf ' %s=%s\n' "$f" "$(cat "$mc/$f")"
    else
      printf ' %s=NOT_EXPOSED\n' "$f"
    fi
  done
  for d in "$mc"/dimm[0-9]* "$mc"/rank[0-9]*; do
    [ -d "$d" ] || continue
    printf ' %s\n' "$d"
    for f in dimm_label dimm_location dimm_ce_count dimm_ue_count; do
      [ ! -r "$d/$f" ] || printf '  %s=%s\n' "$f" "$(cat "$d/$f")"
    done
  done
done
```

If there are no matching controllers, mark EDAC coverage unavailable. Use the platform-supported management and operating system RAS logs instead. Where journal access is authorized, retain the matching UTC time window for EDAC, MCE and platform-reported hardware errors. Journal rate limits, persistence settings and vendor reporting policy can affect what is visible. Do not enable new logging or error injection on a production node.

The boot ID belongs in private qualification evidence, not a public article or external analytics event. Copy the inventory to a controlled acceptance register with a local node identifier. Capture the before-and-after samples for the exact same controller instances and physical inventory; retain timestamps, job ID within the authorized environment, software release and workload parameters.

## Separate hierarchy totals and error classes

For each memory controller, keep the aggregated corrected and uncorrected count series. Keep the DIMM/rank readings separately for localization. Adding a controller total to its children double counts events, and the children may not sum to the parent because location resolution differs. Preserve no-information counters rather than forcing an arbitrary per-DIMM assignment.

Check both endpoint snapshots for valid count fields, boot identity, unchanged controller mapping and reset epoch. If a counter decreases, a controller disappears or the seconds-since-reset value fails to advance consistently with elapsed time, declare the interval discontinuous. A reinitialized driver may reset counters without a reboot. Even monotonic counters are insufficient if an unobserved reset occurred between samples; frequent monitoring and lifecycle records strengthen the result.

The following executable Python fixture tests the interpretation rule on invented counters. It assumes unchanged physical mapping and complete snapshots with matched elapsed time; the time tolerance is an illustrative policy, not a kernel guarantee.

```python
def classify(before, after, elapsed):
    b_boot, b_age, b_ce, b_ue = before
    a_boot, a_age, a_ce, a_ue = after
    if (a_boot != b_boot or abs(a_age-b_age-elapsed) > 2
        or a_ce < b_ce or a_ue < b_ue):
        return "INCOMPARABLE"
    dc, du = a_ce-b_ce, a_ue-b_ue
    if du:
        return f"HOLD: CE={dc}, UE={du}"
    if dc:
        return f"INVESTIGATE: CE={dc}, UE={du}"
    return "NO NEW REPORTED ERRORS"

base = ("bootA", 600, 12, 0)
cases = {
    "steady": ("bootA", 660, 12, 0),
    "corrected": ("bootA", 660, 18, 0),
    "uncorrected": ("bootA", 660, 18, 1),
    "reset": ("bootA", 10, 2, 0),
    "reboot": ("bootB", 660, 12, 0),
}
for name, state in cases.items():
    print(f"{name}: {classify(base, state, 60)}")
```

The local logic run on January 1 produced:

~~~text
steady: NO NEW REPORTED ERRORS
corrected: INVESTIGATE: CE=6, UE=0
uncorrected: HOLD: CE=6, UE=1
reset: INCOMPARABLE
reboot: INCOMPARABLE
~~~

This fixture validates a decision rule, not ECC recovery or an error-reporting driver. A real collector must also handle inaccessible counters, unknown inventory, stale timestamps and controller hotplug. A successful arithmetic result is only a telemetry screen.

## Establish acceptance thresholds before the workload

Run the vendor-approved memory qualification for the target hardware on a dedicated staging node, plus a representative scientific computation with a validated output. Match DIMM population, NUMA policy, core count, memory bandwidth workload, duration and thermal envelope. For workload comparisons, record completed scientifically valid results and the data volume exercised, not only runtime.

An uncorrected error or related unexplained crash should hold the node for authorized investigation; preserve failure logs and determine whether active results or checkpoints require validation. A corrected event calls for triage using the platform manufacturer's thresholds, repeated observations, location confidence and history. No universal corrected-error-per-hour threshold is asserted here. Escalate recurring concentrations even when jobs appear successful. Treat missing visibility as an unresolved evidence requirement.

Do not reset counters, change EDAC parameters, offline memory or replace hardware merely to make a report green. Fleet rollout should require a signed repair or replacement record, requalification at equivalent settings and comparison with the same hardware cohort. Rebaseline explicitly after a repair, reboot or driver change.

For related tests, see [NUMA and HugeTLB admission](/writing/hugetlb-numa-reservation-admission/) and [GPU Xid and ECC fault triage](/writing/nvidia-gpu-xid-ecc-fault-recovery-triage/). Success is a traceable record of node reliability and accepted scientific work, not a one-time zero count.
