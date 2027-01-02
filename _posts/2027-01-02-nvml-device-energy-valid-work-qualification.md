---
layout: post
title: "Qualify GPU device energy per validated result with NVML counters"
seo_title: "NVML GPU Energy: Counter Epochs and Joules per Valid Result"
description: "Use device identity, energy-counter epochs, completed-work accounting and sampling bounds to qualify NVML energy comparisons for GPU infrastructure."
summary: "A local arithmetic fixture rejects counter resets and missing devices; compare joules per correct result only across full, qualified device intervals."
date: "2027-01-02T00:33:24-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/nvml-device-energy-valid-work-qualification/
tags: [NVML, GPU, Energy, Power, Benchmarking, Procurement]
content_type: Technical guide
domain: GPU and accelerator systems
reference_topics: [accelerators, facilities, observability, benchmarking, architecture-procurement]
---

A GPU board's instantaneous power sample does not tell an architect how much energy a completed scientific result or valid inference consumed. An accelerator that draws more power but finishes much faster can be more energy-efficient for a particular workload. The reverse can also be true. A comparison is defensible only when the numerator includes the correct physical device interval and the denominator counts valid completed work, including the failed-attempt costs that were actually incurred during the interval.

The [NVML R525 device-query reference](https://docs.nvidia.com/deploy/archive/R525/nvml-api/group__nvmlDeviceQueries.html) documents `nvmlDeviceGetTotalEnergyConsumption`: cumulative GPU-device energy in millijoules since the driver last reloaded, documented for fully supported Volta-and-later devices. Support is conditional; the API can return not supported or lost-device errors. The [R525 initialization and cleanup reference](https://docs.nvidia.com/deploy/archive/R525/nvml-api/group__nvmlInitializationAndCleanup.html) describes the library lifecycle. These archived interfaces are the pinned reference, not a recommendation to install R525 or a promise that a particular GPU, partition, driver or binding supports the counter. Qualify the running stack where the API is available. Actual GPU measurements are not included here; the executed fixture is arithmetic on synthetic counters.

## Establish where energy is counted

Use the ordinary physical-device identity returned by NVML, with full GPU UUID, SKU, firmware/driver, host inventory and the device set assigned to the work. Ordinal zero is not sufficient: enumeration can differ across environments. Use an authorized dedicated whole-device allocation for an initial qualification. An observed GPU-device cumulative energy value is not inherently a per-process, MIG-instance or per-container meter. Do not attribute the full board's energy to one co-tenant, or add both a physical counter and a child-partition statistic into the same total. The device metric is also not an AC rack, server wall or full cooling energy metric. Meter the broader boundary separately if the procurement gate concerns facility energy.

A sample should carry a monotonic-time observation bracket, the physical GPU identity, return status, reported integer counter and an external observation generation. The generation is an operator/harness continuity record established from driver/device lifecycle and the uninterrupted monitoring interval; it is **not** a field automatically produced by this NVML query. Driver reloads, device disappearance, monitor restarts and maintenance can invalidate continuity. A reset within a sufficiently long interval may produce an endpoint count higher than the initial count, since the new generation can overtake the earlier numeric value. Therefore checking that the difference is nonnegative is necessary but insufficient. Record observed lifecycle events and use uninterrupted sequences, and hold an interval if continuity cannot be established.

For two endpoints on a confirmed generation, energy in joules is the difference of their millijoule readings divided by 1,000. For an exclusive job using multiple GPUs, sum each distinct physical device's qualified interval. The interval average power for a single device is the energy divided by the elapsed seconds between its observations. This average is not an instantaneous power cap or electrical transient rating. Keep power and energy units explicit rather than converting through approximate integer watts.

| Boundary | Numerator | Correct denominator |
|---|---|---|
| One isolated GPU kernel experiment | GPU energy for the full marked interval | Completed validated iterations |
| Multi-GPU solver | Sum of unique participating physical devices | Successful solutions at fixed tolerance |
| Inference run with retries | Device intervals including retry, failure and idle time included by protocol | Unique successful validated outputs, not attempts |
| Whole-rack efficiency | Matched rack-meter energy at defined metering boundary | Same valid work under matching conditions |

A valid computation using a low amount of energy must not be discarded because it was slow or because the workload happened to be idle for part of the interval. Conversely a failed output must not count as useful work. A service should count actual request IDs and model/version/configuration against expected outputs or acceptance checks, and classify discarded, retried or duplicate results separately. For scientific runs use an agreed residual, invariants and relevant physical observable tolerance. Predeclare retry and failure policy; the failure consumed energy even if it produced no deployable result.

## Execute the independent endpoint-reconciliation fixture

Save the following synthetic fixture as `nvml_energy.py`. Two devices contribute 40,000 and 50,000 millijoules, exactly 90 joules over the modeled observations. Thirty valid work results therefore cost three joules each at this **modeled device boundary**.

```python
# Synthetic endpoint data. Units: integer mJ and monotonic ns.
from fractions import Fraction

def reconcile(start, end, completed, expected):
    if set(start) != expected or set(end) != expected:
        return "hold: missing or unexpected device"
    if completed <= 0:
        return "hold: no correct results"
    total = 0
    for d in expected:
        gen0, t0, e0 = start[d]
        gen1, t1, e1 = end[d]
        if gen0 != gen1 or t1 <= t0 or e1 < e0:
            return "hold: discontinuity"
        total += e1 - e0
    return total, Fraction(total, 1000 * completed)

expected = {"A", "B"}
start = {"A": (3, 0, 60000), "B": (8, 0, 90000)}
end = {"A": (3, 1000000000, 100000),
       "B": (8, 1000000000, 140000)}
result = reconcile(start, end, 30, expected)
assert result == (90000, Fraction(3))
print("nominal:", result[0], "mJ;", result[1], "J/valid result")
reset = dict(end, A=(4, 1000000000, 100000))
print("reset despite increasing count:", reconcile(start, reset, 30, expected))
gap = {"A": end["A"]}
print("missing B:", reconcile(start, gap, 30, expected))
print("no successful work:", reconcile(start, end, 0, expected))
bad = dict(end, A=(3, 1000000000, 50000))
assert reconcile(start, bad, 30, expected) == "hold: discontinuity"
```

```console
$ python nvml_energy.py
nominal: 90000 mJ; 3 J/valid result
reset despite increasing count: hold: discontinuity
missing B: hold: missing or unexpected device
no successful work: hold: no correct results
```

The fixture rejects missing devices, zero completed work, decreasing counters and known epoch changes even when the numerical energy increased. The endpoint timestamps here align by construction; a deployed collector must also check sampling-bracket alignment. No claim is made that the fixture's energy numbers came from an actual GPU, or that its continuity model can detect all resets.

## Stage a safe read-and-work test

In the approved test allocation, first inventory the allocated devices with a read-only command, record the driver and model, and confirm that the full intended GPU set is visible:

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
```

The command and following native harness steps are prospective; they were not executed against GPU hardware. Use the matching installed NVML library and headers, or a locally approved binding whose call semantics and units have been checked against the installed library. Avoid relying on a command-line energy field name that may differ by release or support. A collector should initialize NVML, resolve each selected physical device with the UUID lookup function, and invoke `nvmlDeviceGetTotalEnergyConsumption` for every selected handle. Check `nvmlReturn_t` explicitly, retain errors and never consume an uninitialized output buffer. After collection ends call the matching shutdown routine. Do not trigger driver reloads or GPU resets for testing.

Capture a monotonic time immediately before and after each call (the actual meter sampling point or update cadence within that bracket is not established by the API call itself). Record elapsed bracket width separately from reported energy. Before accepting short experiments, observe repeated read-only samples with the same test workload to understand counter increments, update cadence and jitter at that stack. A constant counter over a short period could mean no observed update; it does not establish zero actual energy. Use long enough standardized run durations and repeats to have an energy delta well above counter granularity and collection uncertainty. Predeclare when a sample is too short or misaligned to compare.

Begin a round with the workload quiescent in its staging allocation and all initial readings captured. Explicitly decide whether host initialization, warmup and teardown are part of the efficiency comparison. If excluded, complete and verify warmup before collecting the boundary readings. Run a fixed reproducible workload, count all started and unique validated completed tasks, and ensure all selected device work has completed before taking the closing measurements. Keep numerator windows consistent even if there are no successful results. Record host time separately. For multi-GPU jobs the per-device observations are necessarily made at slightly different times unless the collector offers a separately validated synchronized mechanism. Retain those offsets and reject the run if measured boundary uncertainty exceeds the agreed budget; do not silently claim all reads were simultaneous. Extend duration or redesign the collection barrier if alignment matters materially.

For a short-run reset or transient issue, use an offline test with altered synthetic records rather than forcing a driver reload. When actual NVML returns unsupported, lost GPU, or another error, exclude the comparison as incomplete; do not fill absent energy values from TDP or another GPU's counter. If a supported GPU has a valid read but the process ownership timeline is missing, the energy may still be useful for aggregate fleet reporting, but it is not defensible as exclusive job-level accounting.

## Decision gates and reporting

Compare candidates under matched workload data, quality threshold, concurrency, application configuration, versions, power/clock policy and environmental state. Preserve actual valid work, retries and failure counts, per-device delta, elapsed observation brackets and dispersion across repeated runs. A same-throughput energy advantage at the device boundary is not proof of a whole-system facility savings: networking, CPU memory, storage, fans, conversions and cooling lie outside or differ from the documented GPU metric. If contract acceptance concerns utility costs or cooling requirements, use the rack/facility meter and matched boundary. The figures should be reported side by side, never added where boundaries overlap.

Hold any run with incomplete device set, unknown or changed counter generation, unsupported metric, uncontrolled competing job, absent correctness evidence or unbounded timing mismatch. Do not average a missing sample into a valid comparison. Keep the prior validated procurement baseline and rerun with a qualified configuration. If collector overhead or policy changes interfere with the workload, disable that optional collection in the staging harness and revert to the known-good observation schedule, preserving the evidence rather than replacing it with guessed telemetry. No live GPU, driver reload, power policy change or cluster command was performed in preparing this guide.

## Related engineering guides

- [DCGM GPU telemetry and job attribution](/writing/dcgm-gpu-telemetry-job-attribution/)
- [CPU RAPL energy per valid result](/writing/hpc-cpu-rapl-energy-per-valid-result/)
- [Rack-meter energy boundary reconciliation](/writing/hpc-rack-meter-energy-boundary-reconciliation/)

For a recent research example of why strong feasible baseline selection and measurement boundaries matter, see [Wirewalk Signal: microbatch energy and training schedules](/signal/2026-12-28/#research-frontiers-microbatch-energy-study-finds-simple-feasible-training-schedules-hard-to-beat).
