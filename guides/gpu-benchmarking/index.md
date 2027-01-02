---
layout: resource
title: GPU benchmarking and performance troubleshooting
seo_title: GPU Benchmarking and Troubleshooting Guide for HPC Clusters
description: "Find and isolate GPU training, NCCL, PCIe, input pipeline, power and correctness bottlenecks. Follow a repeatable benchmark plan and download an evidence worksheet."
parent_url: /guides/
parent_title: Problem guides
nav_section: guides
eyebrow: GPU performance engineering
---

Start with the workload that is slow, unstable or failing acceptance. A utilization percentage, single collective test or specification sheet is not enough to establish whether a cluster delivers useful research work. This guide connects the tests to the decisions they can support.

[Download the GPU performance evidence worksheet](/assets/lab-tools/gpu-performance-evidence.csv) · [Save a benchmark run manifest](/assets/lab-tools/benchmark-manifest.json)

## Choose the symptom

<div class="resource-grid">
<section class="resource-card"><h3><a href="#input-and-compute">GPUs are idle or busy but slow</a></h3><p>Separate input starvation, host work, kernel behavior and communication.</p></section>
<section class="resource-card"><h3><a href="#communication">Training stops scaling across nodes</a></h3><p>Compare rank placement, local communication, network rails and collective results.</p></section>
<section class="resource-card"><h3><a href="#reliability">Jobs fail, hang or produce inconsistent results</a></h3><p>Isolate access, device faults, numerical integrity and restart behavior.</p></section>
<section class="resource-card"><h3><a href="#acceptance">A new system or configuration needs acceptance</a></h3><p>Qualify work completed, quality, energy and p99 service latency within the agreed envelope.</p></section>
</div>

## 1. Establish a reproducible baseline

Use an approved isolated benchmark allocation with known GPU, CPU, memory and network resources. Save the exact model, dataset revision, software stack, firmware, rank layout, processor affinity, precision and power policy. Record the allocation, wall-clock timebase, warmup and measurement interval. Use a fixed amount of accepted work or a declared duration and offered load. Define what constitutes correctness, a successful request or completed training work before evaluating changes.

Run a small repeatable workload first, then expand one variable at a time. Compare equivalent job shapes and preserve failed and aborted trials. A one-node reference, controlled multi-node measurement and representative workload with normal concurrency can answer different questions; do not use one as a substitute for the others.

## 2. Input and compute
{: #input-and-compute}

- **[Audit inference goodput by service class](/writing/audit-inference-goodput-by-service-class/).** Compare matched offered-request traces and count queue delay, failures and class-specific acceptance using the offline checker.
- **[Interpret GPU utilization and MFU](/writing/reading-gpu-utilization-mfu-honestly/).** Capture completed tokens or samples, step-time distribution and the exact model FLOP assumption rather than treating utilization as throughput.
- **[Diagnose PyTorch input starvation](/writing/pytorch-dataloader-bottlenecks-hpc-gpu-training/).** Compare the same workload with a controlled input path; record preprocessing, CPU and memory placement, storage reads, and batch readiness.
- **[Read the NVIDIA GPU timeline and kernel counters](/writing/nsight-systems-compute-cache-core-analysis/)** or **[trace the AMD HIP workload](/writing/amd-rocm-rocgdb-rocprofv3-gpu-analysis/)**. Select tools supported by the installed stack and collect a bounded trace after establishing an application baseline. Profiling itself can affect timing.
- **[Join GPU telemetry to the job](/writing/dcgm-gpu-telemetry-job-attribution/).** Preserve device and allocation identity, sampling period, timebase and missing-value handling. See NVIDIA's [DCGM job statistics documentation](https://docs.nvidia.com/datacenter/dcgm/latest/reference/command-line-reference/dcgmi/dcgmi-stats.html) for collection prerequisites and version-specific scope.

If a controlled input change reduces the waiting interval and improves accepted work at unchanged quality, investigate the input path. If it does not, follow the timeline rather than adding more workers blindly. Continue with the [GPU-waiting investigation guide](/guides/gpu-waiting/) for deeper symptom routing.

## 3. Communication and scaling
{: #communication}

- **[Verify PCIe links and locality](/writing/pcie-aer-link-width-gpu-nic-diagnostics/).** Retain the GPU/NIC/NUMA mapping and exact negotiated link details; compare like endpoints before assuming a network bottleneck.
- **[Read NCCL collective benchmarks](/writing/nccl-tests-collective-bandwidth/).** Test representative message sizes, preserve rank mapping and compare the same collective and operation definitions. NVIDIA's [nccl-tests performance notes](https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md) distinguish algorithm bandwidth from the collective-specific bus-bandwidth calculation; neither directly establishes wire goodput or application throughput.
- **[Prove the selected communication path](/writing/ucx-transport-gpu-memory-debugging/)** and **[check rail utilization](/writing/mpi-multirail-multileg/).** Align before/after counter intervals with the job and verify transport selection rather than relying on inventory.
- **[Investigate hung or poorly scaling distributed jobs](/guides/distributed-jobs/)**. Determine which rank or phase stops making progress before using a stress test.

Use the [offline strong-scaling acceptance screen](/guides/strong-scaling-gate/) to retain failed blocks and compare minimum speedup and worst allocation-hour overhead with predeclared thresholds. Use the [benchmark evidence integrity tool](/guides/benchmark-evidence-integrity/) to check collected files against a retained inventory before reviewing the results. Record both isolated collective behavior and application scaling. At a fixed amount of work, strong-scaling speedup is baseline time divided by candidate time; efficiency divides that speedup by the ratio of candidate to baseline accelerator counts. For weak scaling, keep the work assigned per accelerator comparable and report total throughput and time separately. Neither measure removes quality or placement differences.

## 4. Reliability and recovery
{: #reliability}

- **[Validate Slurm device isolation](/writing/slurm-cgroup-v2-gpu-isolation-validation/)** before blaming the drivers for inaccessible GPUs or misplaced work.
- **[Triage NVIDIA Xid and ECC faults](/writing/nvidia-gpu-xid-ecc-fault-recovery-triage/).** Correlate error, device, timestamp and workload; preserve logs and use the site's escalation policy. NVIDIA [DCGM active diagnostics](https://docs.nvidia.com/datacenter/dcgm/latest/reference/command-line-reference/dcgmi/dcgmi-diag.html) can consume significant resources, so coordinate active tests with administrators and workload owners.
- **[Separate numerical integrity from training repeatability](/writing/reproducibility-is-not-gpu-correctness/).** Use the [matched-run quality auditor](/writing/audit-training-acceptance-across-matched-runs/) to evaluate equivalent independent trials, not to certify absence of hardware corruption.
- **[Benchmark checkpoint save and restart](/writing/distributed-ai-checkpoint-storage-restart-testing/)**. Record time to the next valid application result, not just checkpoint write bandwidth.

Do not reset a device, change link or power settings, stress shared systems or promote a new configuration based solely on this guide. Use approved isolation and rollback procedures.

## 5. Acceptance and purchasing
{: #acceptance}

Compare candidate configurations against a written baseline and thresholds. Agree on the workload and acceptance criteria before observing which supplier or topology wins.

- [GPU power-budget screening](/writing/compare-gpu-configurations-under-a-power-budget/) combines observed peak IT power, accepted throughput, p99 latency, quality and energy. The downloadable script is an offline comparison aid, not an electrical safety calculation.
- [Training quality across matched runs](/writing/audit-training-acceptance-across-matched-runs/) checks the outcome of repeated training experiments against an agreed baseline.
- [Cluster acceptance plan](/guides/cluster-acceptance/) includes communication, distributed storage, and recovery. [Buy capacity your jobs can use](/writing/buy-gpu-capacity-your-jobs-can-use/) and [buy useful work under the rack power envelope](/writing/buy-useful-work-under-the-rack-power-envelope/) explain the architecture decisions behind the comparison.

## Record the decision, not just a score

Use the [GPU performance evidence worksheet](/assets/lab-tools/gpu-performance-evidence.csv) to pair each question with a baseline, candidate, units, threshold and raw evidence reference. It is a blank planning worksheet with every row marked `not_run`. Complete it with your own observed values, interpretation, and action owner. Write `not_applicable` with a rationale when a test does not fit. Keep identifiers or sensitive telemetry private.

A meaningful acceptance record keeps successful and unsuccessful trials, missing measurements, and remaining limits. Reserve time for a repeat run and document the previous supported configuration before a change. Read the [latest Wirewalk Signal research](/signal/) for new methods to evaluate, or [explore the benchmark service](/services/hpc-ai-benchmarking/) for independent testing support.

[Explore more practical checks in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).

## Evaluate inference state placement

[Compare CPU/GPU state-offload options at a shared service target](/writing/accept-inference-state-offload-at-service-target/). Use the [staging worksheet](/assets/lab-tools/inference-state-offload-acceptance.csv) to record latency attainment, host resource demand and correctness through migration.

For heterogeneous latency histograms, screen observed-success quantile and offered-deadline uncertainty with the offline [sharded latency bound audit](/guides/sharded-latency-bound-audit/).
