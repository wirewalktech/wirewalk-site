---
layout: post
title: "Measure CPU package energy per valid HPC result with RAPL"
seo_title: "HPC Energy Benchmarking: Linux RAPL Counter Wrap and Joules per Result"
description: "Compare CPU solver energy per validated result using Linux powercap energy counters without double-counting domains or treating package energy as wall power."
summary: "A counter-safe arithmetic fixture and repeatable energy protocol for comparing CPU solver configurations."
date: "2027-01-01T09:09:00-05:00"
category: HPC
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/hpc-cpu-rapl-energy-per-valid-result/
tags: [HPC, CPU, Energy, RAPL, Linux, Benchmarking]
content_type: Benchmark methodology
domain: Compute and energy
---

A lower average CPU wattage is not necessarily a lower-energy solution. A solver that runs longer may consume more energy to produce the same validated result. Before selecting a CPU architecture or frequency policy on the basis of energy efficiency, establish what was actually measured, which domains it includes and whether the counter values cross their reporting range.

This guide uses Linux 6.12 Intel RAPL powercap documentation and an original local arithmetic fixture. No package energy, solver performance or full-node energy measurement was performed for this article.

## Identify the energy domains

In Linux, the [powercap interface documentation](https://docs.kernel.org/6.12/power/powercap/powercap.html) explains the hierarchy of control types and power zones. RAPL exposes supported energy-monitoring attributes in microjoules, including the range of the energy counter; it is not a facility for instantaneous package power values. Domain support depends on processor, firmware, kernel and permissions.

Inspect the hierarchy on an approved dedicated benchmark node:

```bash
uname -r
lscpu
find -L /sys/class/powercap -maxdepth 5 -name energy_uj -print
```

For a selected available zone, capture its identity and counters without changing anything:

```bash
cat "$ZONE/name"
cat "$ZONE/max_energy_range_uj"
cat "$ZONE/energy_uj"
```

Resolve symlinks and deduplicate zones in your own collector. Avoid recursively summing all `energy_uj` files: a package may contain subzones. Do not add a subzone to its parent unless the platform's domain documentation establishes non-overlap, and never assume undocumented DRAM, accelerator, NIC, fan or power-supply energy is included. A host with no readable RAPL counters needs a different approved measurement instrument; missing energy is not zero.

## Make counter arithmetic robust

Let the previous and current reading be in microjoules and let the documented counter range be `R`. With a validated assumption of no resets and at most one wrap, the difference is current minus previous when readings increase, and `R - previous + current` when they decrease.

The polling interval must be shorter than the possible wrap time at an independently justified upper bound on power. For a range of `R` microjoules and bound of `P` watts, the upper interval must be below `R / (1000000 * P)` seconds; choose an additional safety margin. A delayed poll can hide multiple wraps even when the next value appears larger, so validate actual monotonic time between samples. A node reset, suspend, zone replacement, changed range or device reinitialization invalidates the interval. A modular delta is not evidence that such events did not occur.

The following integer fixture was executed in the local Python environment on synthetic inputs. It verifies arithmetic only:

```python
def energy_delta_uj(previous, current, counter_range):
    if counter_range <= 0 or not (
        0 <= previous < counter_range
        and 0 <= current < counter_range
    ):
        raise ValueError("invalid energy counter reading")
    return (current - previous) % counter_range

assert energy_delta_uj(200, 850, 1000) == 650
assert energy_delta_uj(950, 100, 1000) == 150
try:
    energy_delta_uj(1000, 100, 1000)
except ValueError:
    print("2 delta checks and 1 bounds check passed")
else:
    raise AssertionError("out-of-range counter accepted")
```

A fixture passing means only that the selected arithmetic examples behaved as intended; neither 1000 microjoules nor any of its inputs is a real platform reading.

## Compare configurations on useful work

On an exclusive CPU node, pin the software, input, numerical correctness tolerance, threads/ranks, allocation, policy settings, cooling conditions and initial data state. Sample each approved non-overlapping package zone across the complete timed run, including the same startup boundary and any required post-processing. Record actual elapsed time, counter ranges and timestamps, output correctness and process completion. Repeat and alternate candidates to expose drift and outliers.

Report joules per successful validated case: the sum of accepted package microjoules divided by one million, divided by the count of equivalent valid results. Also report elapsed time, jobs completed, package coverage and package-average watts. Report a failed or non-converged solver separately, not as an energy-efficient result. Preserve raw per-zone measurements and do not quietly subtract idle power to make a result look better; if reporting baseline-adjusted results, define the measurement boundary and also provide gross values.

For a procurement decision, extend the test to calibrated node/rack energy meters if total facility electricity is the intended comparison. Package-only RAPL results cannot establish total cost of electricity or facility efficiency. Leave package power limits unchanged during measurement unless a separate operator-approved policy experiment explicitly controls and restores them. Related: [useful work under the rack power envelope](/writing/buy-useful-work-under-the-rack-power-envelope/) and [power-budget GPU comparisons](/writing/compare-gpu-configurations-under-a-power-budget/).
