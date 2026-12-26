---
layout: post
title: "Qualify AMD ROCm and RCCL as a collective release unit"
seo_title: "AMD ROCm RCCL Validation: Collective Fabric Acceptance and Troubleshooting"
description: "Isolate AMD GPU collective failures with version provenance, topology and link checks, bounded RCCL workloads and application correctness gates."
summary: "Pin the AMD accelerator stack, prove local and cross-node collective correctness, and narrow regressions before changing transport settings."
date: "2026-12-26T11:58:00-05:00"
category: "Benchmarking"
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/amd-rccl-collective-release-qualification/
tags: [AMD, ROCm, RCCL, GPU, Collective Communication, HPC]
content_type: Technical guide
domain: GPU and accelerator systems
---

For an AMD accelerator deployment, a successfully loaded ROCm runtime does not establish that multi-GPU collectives are reliable. Communication spans the device runtime, topology, RCCL library, transport plugins, network devices and the application launcher. A library picked up from an unexpected path or a failing intra-node link can present as a distributed training slowdown.

This procedure uses AMD's [ROCm 7.2.3 RCCL troubleshooting reference](https://rocm.docs.amd.com/projects/rccl/en/docs-7.2.3/how-to/troubleshooting-rccl.html), documenting RCCL 2.27.7, as an explicit baseline. It is not a claim that this is the current or preferred release for all AMD platforms. Verify the installed platform compatibility and software matrix before any qualification. This complements [AMD GPU profiling](/writing/amd-rocm-rocgdb-rocprofv3-gpu-analysis/) and [collective bandwidth methodology](/writing/nccl-tests-collective-bandwidth/), and focuses on AMD release provenance and separating failures.

## 1. Establish the version and topology on every node

Reserve a dedicated staging allocation under the site's scheduler. Choose representative nodes of the same accelerator model and system configuration; keep the CPU and GPU placement policy, network path, link widths/rates, test binary and configuration identical in control and candidate runs. Do not alter system-wide NUMA balancing, kernel modules, NIC firmware or network settings on production nodes. Some troubleshooting documentation prescribes administrator-side tuning for a reproduction environment; that is not a safe universal default.

The ROCm reference lists these read-only inventory commands. Run only those available in the pinned installation and record errors explicitly rather than interpreting missing features as healthy ones.

```bash
cat /opt/rocm/.info/version
rocminfo
amd-smi static --driver
amd-smi topology
amd-smi firmware
amd-smi xgmi
```

Collect the actual library dependencies of your approved test binary, as well as the expected RCCL library, with `ldd` for trusted artifacts only. Save the MPI and ROCm versions and relevant launcher/library environment, not secrets or the entire job environment. Compare node by node; one changed component may be sufficient to invalidate the comparison. The command output and all platform identifiers remain restricted.

## 2. Bound the first collective tests

Build or obtain an approved RCCL test release compatible with the ROCm stack; pin its exact revision and build options. The [RCCL tests repository](https://github.com/ROCm/rccl-tests) documents options for device count and message size. That historical repository is marked moved; consult the linked maintained source or the pinned archived revision used by the site. Do not clone arbitrary code straight onto an operational node.

Using a staged, approved `all_reduce_perf` binary and two visible GPUs belonging exclusively to the allocation, the following documented-style invocation places a finite message sweep under GNU timeout. Confirm actual flag support with local help; two devices in one process must match the test's device allocation. This command has not been executed on AMD hardware here.

```bash
NCCL_DEBUG=VERSION timeout 120s ./build/all_reduce_perf \
  -b 8K -e 64M -f 2 -g 2
```

Start with an appropriately smaller allocation if that message range would exceed approved scratch/buffer capacity; validate the tool-specific memory requirements. Preserve stdout/stderr, exit status, correctness/error fields and the entire sweep. A timeout is a failure of the bounded case, not merely missing performance data. If the binary doesn't report a successful validation result, don't admit it on bandwidth alone.

Next run representative one-node multi-process tests with one GPU per worker and a validated launcher; then bounded two-node and larger-ring tests using an approved site-specific MPI or scheduler invocation. Make sure actual GPU IDs/ranks and CPU affinity match intended placement. Submitting a larger process count without confirming the launcher/network path can test the wrong fabric. Use the exact same operation, message sizes, dtype, reduction and repetition policy in baseline and candidate runs. Per-test latency and algorithm bandwidth are distinct from reported bus bandwidth; consult the test repository's performance metric definitions.

## 3. Narrow a failure before tuning

If same-node tests fail, examine device visibility, runtime and XGMI path/health with the documented AMD diagnostics before blaming the data-center fabric. If local tests pass and the cross-node case fails, review the actual transport selection, rank-to-NIC locality and link/counter deltas. Compare identical topology and known-good software. Do not change multiple environment or fabric knobs to coax a single passing case.

Use `NCCL_DEBUG=VERSION` on bounded initialization cases to identify the actual loaded RCCL version. For targeted failures, the cited AMD guide documents `NCCL_DEBUG=INFO` and per-rank log files such as `NCCL_DEBUG_FILE=rccl.%h.%p.log`. Set logs in a bounded private directory with `umask 077`; debug logs may expose topology and system details. Never compare measured performance of a debug-heavy run against an uninstrumented baseline without accounting for the instrumentation.

## 4. Require the application-level result

The gate matrix should retain pass/fail and timeouts from the one-node and cross-node collectives, supported dtype/size coverage, configuration/physical link evidence, repeat-run distributions and at least one representative training or scientific application's output/correctness and completed work. A fast all-reduce does not prove that a workload's other collective or data-preparation phases are healthy.

When the release fails, keep the previously qualified image/module and firmware/runtime combination intact. Restore the approved software environment as a unit under the site's maintenance procedure, repeat inventory and rerun the failing and control cases. Do not generalize benchmark outcomes by accelerator model alone. This article provides a documentation-backed qualification sequence, not measured RCCL performance or a hardware-specific supported configuration.

[More in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).
