---
layout: post
title: "Accept NVIDIA GPU peer paths with a directional pair matrix"
seo_title: "NVLink and PCIe GPU Peer Bandwidth: Pairwise Acceptance Testing"
description: "Build a GPU UUID-based directional peer-path matrix with nvbandwidth and distinguish unsupported peer access from slow or degraded paths."
summary: "Verify peer capability, transfer correctness and link-class bandwidth for each allocated accelerator pair before multi-GPU workload acceptance."
date: "2027-01-01T07:56:00-05:00"
category: GPU Infrastructure
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/gpu-peer-memory-pair-admission-matrix/
tags: [GPU, NVIDIA, NVLink, PCIe, NVBandwidth, Topology, Acceptance]
content_type: Benchmark methodology
domain: GPU and accelerator systems
---

An accelerator node can report every expected GPU and still be unsuitable for a workload that assumes efficient device-to-device movement. A single aggregate collective number can hide a slow directed pair or a configuration where direct peer addressing is not supported. Node acceptance therefore needs a directional matrix indexed by physical GPU identities, not just a list of detected devices.

This procedure is for a dedicated staging node with a supported NVIDIA driver, toolkit and `nvbandwidth` build. It does not report measured link speeds. [NVIDIA's topology documentation](https://docs.nvidia.com/deploy/nvidia-smi/) explains the link labels returned by `nvidia-smi topo -m`. The [CUDA 12.8.2 programming guide](https://docs.nvidia.com/cuda/archive/12.8.2/cuda-c-programming-guide/index.html#peer-to-peer-memory-access) separately defines peer addressing capability. A topology label and a successful memory access are distinct kinds of evidence.

## 1. Freeze the pair identities

Use an allocation containing every GPU under test with no competing tenant jobs. Choose one exact tool build and record its source commit. The [nvbandwidth project](https://github.com/NVIDIA/nvbandwidth) documents supported toolchains and tests; use an approved installed binary and its matching README, rather than installing packages on the production node.

```bash
nvidia-smi --query-gpu=index,uuid,pci.bus_id,name,driver_version --format=csv
nvidia-smi topo -m
nvidia-smi topo -p2p r
nvidia-smi topo -p2p w
./nvbandwidth --version
./nvbandwidth --help
./nvbandwidth -l
```

The topology peer-read and peer-write flags must be present in the installed driver; check `nvidia-smi topo --help` first. Save the mapping between CUDA enumeration and physical UUIDs using the tool inventory, confirming visibility restrictions and device ordering. Do not assume that GPU0 inside a job is the system-wide GPU0. For nodes with virtualization or MIG, use a separate qualification against the instance type and do not compare it with a full-device baseline.

Partition all directed pairs into expected path classes from the system contract: same accelerator island or switched high-bandwidth path, same PCIe switch, different root complex, and any explicitly unsupported peer pairs. Preserve architecture-dependent exceptions rather than demanding equal performance from inherently different paths.

## 2. Record a directional benchmark

The [nvbandwidth README](https://github.com/NVIDIA/nvbandwidth/blob/main/README.md) documents a list operation, selected cases, sample count, and transfer buffer size. Its copy-engine device-to-device write case explicitly labels the matrix row as receiver and column as sender. Do not generalize that direction convention to another case without reading its description.

Confirm these exact options exist in the qualified build. If the installed release lacks them, adopt the matching documentation rather than guessing renamed switches. With a scheduler-approved exclusive allocation and sufficient memory headroom, run a bounded sweep. Values here are test parameters, not targets or results.

```bash
set -euo pipefail
timeout 600 ./nvbandwidth -t device_to_device_memcpy_write_ce \
  --testSamples 5 --bufferSize 64 > pairs64.txt
timeout 600 ./nvbandwidth -t device_to_device_memcpy_write_ce \
  --testSamples 5 --bufferSize 256 > pairs256.txt
```

The buffer size is in MiB in the tool's documented CLI; check the help text for the chosen build. Do not skip the tool's payload verification. Retain stdout, stderr and return code (capture them separately in the staging log), device inventory, and reported skips or unavailable entries. A diagonal is not a peer observation. A zero off-diagonal entry, waived test, missing value or unsupported capability is not an observed zero-speed link unless the tool explicitly identifies it as such.

Repeat the measurements in an identical release on matched nodes. Add a separately identified concurrent-copy or SM-copy case where listed and relevant, since one-copy measurements cannot prove aggregate bisection throughput. Follow with a communication-library or real workload acceptance run; the peer matrix is a diagnostic baseline, not a substitute.

## 3. Set acceptance thresholds by class

Define acceptance limits before testing. Compare a directed pair only with a matching topology class and transfer pattern under the same buffer size, clocks, firmware and software. Record the minimum, median and direction imbalance across the class, and preserve every excluded pair's reason.

A reproducible outlier across several samples deserves a targeted comparison: inspect the physical link and topology, host path, device health and error-counter changes; check whether the same UUID reproduces with another peer. A missing peer capability on bare-metal Linux may involve platform IOMMU/ACS configuration, but changes to DMA protection are security-sensitive. Consult the platform vendor's supported configuration and security review. Do not disable IOMMU or change ACS as an ad hoc benchmark fix.

If a mandatory supported pair fails capability, transfer verification or its class-specific limit, isolate that node from the intended multi-GPU profile until diagnosed. Roll back to the prior validated software image or placement contract and rerun the exact matrix. Preserve the physical mapping so maintenance that renumbers devices cannot disguise a regression.

Related procedures: [physical rail identity](/writing/nccl-physical-rail-identity-audit/), [GPU rank affinity](/writing/gpu-rank-affinity-contract/) and [PCIe health diagnostics](/writing/pcie-aer-link-width-gpu-nic-diagnostics/).

Related engineering method: [Qualify SYCL USM across queue and context boundaries](/writing/sycl-usm-context-dependency-qualification/).
