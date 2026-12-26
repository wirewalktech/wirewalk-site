---
layout: post
title: "Compare GPU configurations under a power budget"
seo_title: "GPU Power Budget Acceptance Test: Goodput, Peak Watts and Energy"
description: "A practical matched-run GPU procurement test plan, with an offline Python auditor for peak IT power, accepted work, energy, p99 latency and quality."
summary: "Compare candidate GPU configurations at the same measured IT boundary using reproducible acceptance criteria and a downloadable offline audit."
date: "2026-12-23T08:10:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/compare-gpu-configurations-under-a-power-budget/
tags: [GPU, HPC, Power, Benchmarking, Operations]
---

When rack or cluster IT power is constrained, compare configurations on accepted workload throughput rather than accelerator count. This procedure turns the argument in [Wirewalk Analysis](/writing/buy-useful-work-under-the-rack-power-envelope/) into a bounded acceptance screen. The [AMD research entry](/signal/2026-12-21/#research-frontiers-amd-power-aware-planning-compares-more-capped-gpus-against-fewer-at-full-power) motivates the comparison but does not establish which configuration will win on a different system.

## 1. Define a measurement contract

Work with the site facilities and platform teams to identify the approved IT power boundary and reserve; do not derive a safe electrical operating limit from GPU readings. Compare at the same boundary, including host, fabric and any storage inside it, and use the same meter type, calibrated timebase, sampling interval and integration window. Document any excluded loads. Short excursions below the meter's resolution cannot be excluded by its recorded peak. Electrical protection and cooling acceptance remain separate qualified-engineering tasks.

**Why the integration window is part of the contract.** Supercomputer power rankings ran into this. A [2015 SC paper by Scogland and colleagues](https://rivoire.cs.sonoma.edu/pubs/scogland.2015.node.sc.pdf) examined the Level 1 rule then used for Green500 and Top500 power submissions, which required a reading over only 20% of the benchmark's core phase. On the GPU cluster L-CSC, the first 20% of the run averaged 63.9 kW and the last 20% averaged 46.8 kW. On the CPU system Colosse, the first 20%, last 20% and full core phase agreed within 0.25%. One rule left very different room to pick a flattering window. The authors recommended measuring the entire core phase, and the paper reports that the Energy Efficient HPC Working Group methodology adopted that.

Select a repeatable workload and define accepted work units in advance, such as requests successfully completed within the workload's quality and deadline policy. Match the offered load, model, data, runtime, parallelism semantics, precision and evaluation policy. Agree on warmup, measurement window, failed-job accounting and retry treatment. Use paired workload seeds or identical traces over independently launched repeats; record raw run IDs and timing.

| Measurement | Required evidence |
| --- | --- |
| Peak IT watts | Largest observed input reading during each run at the agreed physical boundary. |
| Energy Wh | Integrated input energy over the corresponding run, not GPU thermal design power multiplied by runtime. |
| Duration s | Same workload accounting period as the energy reading. |
| Accepted work | Completed units meeting the declared correctness and deadline policy. |
| p99 ms | Consistent request-level tail calculation across identical latency definitions. |
| Quality gate | Independent workload-specific correctness/quality test, including failures. |

Keep separate evidence for firmware, accelerator/host topology and policy settings. Do not intentionally drive a production system against electrical or thermal limits.

## 2. Collect telemetry without changing settings

Inspect the installed tools and their versions. On a supported NVIDIA driver, consult the [NVIDIA System Management Interface documentation](https://docs.nvidia.com/deploy/nvidia-smi/index.html), including device power versus module power reporting. The documented read-only query is `nvidia-smi -q -d POWER`. On an AMD SMI stack, for example the [ROCm 7.14.1 AMD SMI CLI documentation](https://rocm.docs.amd.com/projects/amdsmi/en/docs-7.14.1/how-to/amdsmi-cli-tool.html), inspect the documented `amd-smi metric --power` interface and installed version's help. Available sensors and their measurement scope depend on hardware and software. Neither command replaces measured rack input.

Only a designated operator should apply a supported, previously approved cap to an isolated test allocation under the site's change-control and rollback procedure. Preserve the prior qualified configuration. This guide does not provide power-changing commands or claim that any physical platform was tested.

## 3. Apply the same gates to every configuration

Download the [Python auditor](/assets/lab-tools/gpu-power-envelope-audit.py) and [CSV fixture](/assets/lab-tools/gpu-power-envelope-fixture.csv). The script reads a file locally using the Python 3 standard library and does not connect to hardware. It requires at least two configurations and three matched repeats for this lightweight screening method. It checks the worst observed IT peak against budget minus reserve, lowest repeat goodput, worst per-repeat p99 and every repeat's quality gate. Qualified configurations are ranked by their minimum observed goodput; aggregate work/energy is shown separately. A tie is ordered by configuration name, not claimed as a significant performance difference.

These commands were executed in the editorial workspace on December 23, 2026, with the deliberately constructed fixture. The values are not physical GPU telemetry or a measured cluster benchmark. The chosen wattage and latency limits are fixture-specific, not recommendations for a physical installation.

```console
$ python3 gpu-power-envelope-audit.py gpu-power-envelope-fixture.csv --budget-w 4600 --reserve-w 250 --max-p99-ms 110 --min-goodput 30
matched_repeats=3 it_limit_w=4350
4-full: peak_w=4250 min_goodput=30.00 max_p99_ms=100 work_per_kwh=28247.4 PASS
6-capped: peak_w=4100 min_goodput=34.67 max_p99_ms=105 work_per_kwh=34565.2 PASS
8-capped: peak_w=4650 min_goodput=39.67 max_p99_ms=150 work_per_kwh=33644.9 FAIL:power,p99
qualified_rank=6-capped,4-full
SCREEN PASS
$ python3 gpu-power-envelope-audit.py gpu-power-envelope-fixture.csv --budget-w 4000 --reserve-w 250 --max-p99-ms 110 --min-goodput 30
matched_repeats=3 it_limit_w=3750
4-full: peak_w=4250 min_goodput=30.00 max_p99_ms=100 work_per_kwh=28247.4 FAIL:power
6-capped: peak_w=4100 min_goodput=34.67 max_p99_ms=105 work_per_kwh=34565.2 FAIL:power
8-capped: peak_w=4650 min_goodput=39.67 max_p99_ms=150 work_per_kwh=33644.9 FAIL:power,p99
qualified_rank=none
SCREEN FAIL
$ echo $?
1
```

The CSV columns are `configuration,repeat,peak_it_w,energy_wh,duration_s,accepted_work,p99_ms,quality_pass`. The identifiers must match across configurations, and quality is `true` or `false`. All physical values must be finite; energy, duration and peak power must be positive. Average power inferred from energy and time cannot exceed the recorded peak for the same boundary and window. Exit 0 indicates at least one eligible candidate, 1 none, and 2 invalid input. A passing screen does not imply electrical safety, statistical equivalence or capacity under untested workloads.

<figure class="lab-figure"><img src="/assets/diagrams/compare-gpu-configurations-under-a-power-budget.svg" alt="Bars of worst observed peak IT watts for the three fixture configurations against the 4,350 W limit, with minimum goodput, worst p99 and the audit result beside each." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>The first fixture run as a picture.</strong> Compare each bar with the dashed limit, then read across; the configuration with the most goodput is the one that fails power and p99.</figcaption></figure>

## 4. Review before promotion

Replace the fixture with actual paired, independently launched run evidence. Archive the raw meter series, request or job logs, quality evaluation, sampling method, configuration manifest and exact command. Never discard failing runs or adjust thresholds after seeing results. Test sustained mixed load, recovery and low/high offered load separately; GPU sharing may introduce power-related contention even with separate partitions.

For long training runs, use a workload-appropriate turnaround or step-tail definition rather than treating serving p99 as a universal metric, and adapt the data contract explicitly. Include the [matched training-quality audit](/writing/audit-training-acceptance-across-matched-runs/) and [cluster acceptance plan](/guides/cluster-acceptance/). A faster configuration that fails quality, power or latency is not a qualified candidate. Hold promotion, collect the raw evidence, and have the operator restore the prior approved settings if necessary. Retest with a predeclared workload and controlled changes.

Use the [GPU benchmarking and troubleshooting guide](/guides/gpu-benchmarking/#acceptance) to combine the power-envelope screen with fabric, workload quality and recovery testing.
