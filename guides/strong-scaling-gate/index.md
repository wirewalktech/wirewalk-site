---
layout: resource
title: HPC strong-scaling allocation gate
seo_title: HPC Strong Scaling Acceptance Calculator for Speedup and Allocation Hours
description: Screen matched fixed-work HPC benchmark runs for minimum speedup, allocation-hour cost, correctness and missing or failed repetitions using an offline Python tool.
parent_url: /guides/gpu-benchmarking/
parent_title: GPU benchmarking and troubleshooting
nav_section: guides
eyebrow: Downloadable benchmarking decision tool
permalink: /guides/strong-scaling-gate/
---

A faster solver using twice the GPUs is not automatically the better procurement choice. Keep the scientific workload fixed and compare elapsed time against the resources reserved to finish that work. A candidate may achieve lower latency but spend more GPU-hours, or fail an individual repeat. The gate below explicitly retains both outcomes.

Download the [offline strong-scaling screen (Python)](/assets/lab-tools/strong-scaling-gate.py) and [synthetic paired input CSV](/assets/lab-tools/strong-scaling-gate-fixture.csv). The tool uses only the Python 3.9+ standard library and runs locally under the [MIT license](/assets/lab-tools/LICENSE.txt). It neither submits cluster jobs nor transmits data.

## Predeclare the comparison

Use one fixed problem, mesh or model revision, input and output, precision, convergence protocol and correctness threshold. A physical work identity must be determined from the benchmark manifest, not guessed from a filename. Keep accelerator model, clock/power policy, software versions and node class fixed; vary only the allocation geometry under test. If the result changes materially, it is not a strong-scaling comparison.

Choose at least three matched blocks before testing, with baseline and candidate runs in each. Alternate ordering or randomize within blocks when practical; preserve failed and unrun repetitions. Use a representative isolated allocation, capture placement and retain raw logs privately. Use one allocation unit type (e.g. identical GPUs or CPU cores) for the whole register, not a mixture of node counts and GPU counts. Seconds must cover the same agreed execution boundary; record staging, queueing or license delay separately. Include all reserved units even if a rank leaves some idle.

The minimum speedup and maximum allocation-hours ratio must be determined before reviewing the results. The formulae are based on elapsed time for the same accepted amount of work:

| Measure | Calculation |
| --- | --- |
| Paired speedup | baseline seconds / candidate seconds |
| Scaling efficiency | speedup / (candidate units / baseline units) |
| Allocation-hours ratio | (candidate seconds × candidate units) / (baseline seconds × baseline units) |

An hours ratio above one means higher resource time for the fixed problem, not necessarily higher invoice cost. Unit price, license reservations, energy, queue latency and recovery are separate business constraints. For discussion of paired design and cost assumptions, see the [blocked-pair test guide](/writing/test-hpc-benchmarks-with-blocked-pairs/) and [GPU-hour cost denominators](/writing/model-hpc-gpu-hour-cost-denominators/).

## Prepare the register

The CSV has six fields: block, configuration, work_id, units, seconds, status. Each configuration needs the exact same block IDs as the reference, one fixed positive allocation size, and one work identity. The baseline must have at least three accepted runs. An accepted row means the result has already passed the independent workload correctness check, not merely that the program exited zero. Failed rows retain elapsed time when measured; mark unrun rows `not_run` with blank seconds. If an attempted run lacks elapsed time, resolve the missing record before using this version of the screen.

Use a local [benchmark run manifest](/assets/lab-tools/benchmark-manifest.json) alongside the CSV to specify the job and evidence. Do not include customer identifiers or credentials. This tool validates declarations; it cannot verify that two work IDs actually identify equivalent jobs.

## Exercise the deterministic screen

Download the files together to a working directory and invoke:

```bash
python3 strong-scaling-gate.py strong-scaling-gate-fixture.csv \
  --baseline base --minimum-speedup 1.6 --max-hours-ratio 1.3
```

The supplied CSV deliberately includes a passing layout, a slower accepted layout and a layout with failed/unrun repetitions. It is synthetic, not performance data. The local arithmetic fixture produced the following values (selected fields from the emitted JSON):

| Candidate | Decision | Minimum speedup | Maximum allocation-hours ratio |
| --- | --- | ---: | ---: |
| layout-a | pass | 1.777778 | 1.125000 |
| layout-b | hold | 1.315068 | 1.520833 |
| layout-c | hold | not reported | not reported |

The tool returns 0 only when all candidates pass both predeclared gates in every block; 1 means at least one candidate is held; 2 signals invalid input. The fixture returns 1. An unaccepted block holds that entire candidate: speedup is deliberately not computed from successful-only blocks. The output also reports median paired speedup and median paired efficiency for candidates that completed every block. Displayed numbers are rounded to six decimal places after gate evaluation.

## Make the engineering decision

Review each held candidate's raw evidence and distinguish performance from actual scientific failure, input mismatch or missing run. Do not discard inconvenient blocks or revise the threshold after seeing which layout wins. If the candidate must be retested, preserve the original register and create a new version with matched repetitions, including representative job sizes and realistic competing workload conditions. A screen that passes three blocks is a deterministic acceptance criterion, not a statistical confidence interval, forecast, or evidence about untested clusters.

Then combine an accepted candidate with peak-memory and placement evidence, queueing, power, license availability, cost and recovery tests. Keep the prior qualified configuration until the new one passes the full [acceptance release planner](/guides/acceptance-release-planner/) and approvals.

**Related resources:** [GPU benchmarking](/guides/gpu-benchmarking/) · [Cluster acceptance](/guides/cluster-acceptance/) · [HPC application guides](/applications/) · [Engineering field library](/guides/engineering-field-library/).
