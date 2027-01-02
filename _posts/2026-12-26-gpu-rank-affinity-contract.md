---
layout: post
title: "Prove GPU rank affinity inside the allocation"
seo_title: "GPU Rank Placement and CPU NUMA Affinity Validation for Distributed Jobs"
description: "Validate process-visible GPU identity and CPU affinity against a predeclared topology map on every allocated rank."
summary: "Check the job's actual CUDA view, CPU affinity and physical GPU identifiers before interpreting distributed performance."
date: "2026-12-26T12:03:00-05:00"
category: GPU Infrastructure
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/gpu-rank-affinity-contract/
tags: [GPU, CUDA, NUMA, HPC, Slurm, Placement]
content_type: Technical guide
domain: GPU and accelerator systems
---

A node's topology diagram is not a record of where a process actually ran. A well-connected GPU can be paired with a CPU mask from another NUMA domain; two workers may see device index zero while actually using different devices, or mistakenly share one physical device. The benchmark will then measure an accidental placement rather than the system that was purchased.

This guide is about verifying a declared process-to-device map. It complements [parallel training topology design](/writing/distributed-training-parallelism-topology/) and [MPI placement benchmarking](/writing/benchmark-mpi-placement-before-buying-more-cores/), rather than replacing them. The examples target Linux, NVIDIA CUDA and single-process-per-GPU workloads with exclusive whole GPUs. MIG, CPU oversubscription, virtual GPUs and deliberately multi-device processes require different acceptance rules.

## 1. Freeze the intended allocation

Before launch, agree on node names (or restricted aliases), global rank, local rank, expected GPU UUID, permitted CPU set and expected accelerator/fabric locality. The CPU set must come from the intersection of the proposed placement and the scheduler-allocated cores—not every CPU physically near a device.

On an approved staging or allocated node, capture its topology and stable device identifiers using the [NVIDIA nvidia-smi topology documentation](https://docs.nvidia.com/deploy/nvidia-smi/). The available options and reported fields depend on the installed driver; confirm them with local help. The topology matrix describes connections and affinities but not communication throughput.

```bash
nvidia-smi --query-gpu=index,uuid,pci.bus_id --format=csv
nvidia-smi topo -m
nvidia-smi topo -p2p r
```

Use the physical identity rather than the row number as the join key. NVIDIA documents that device enumeration order need not be consistent between reboots. Capture the same inventory again after a release, reimage or hardware replacement. Set a new map after the scheduler allocates nodes, rather than using stale serial numbers in a persistent job script.

## 2. Record each worker's observed placement

Collect inside the worker after its intended device selection and before the workload starts. The following CUDA runtime probe is designed for a dedicated full-GPU process. The API references are [CUDA 12.8.1 device management](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__DEVICE.html) and [device properties](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/structcudaDeviceProp.html). Compile against the installed CUDA toolkit in staging. It calls device queries and does not allocate GPU buffers; the program is a documented recipe, not a tested hardware run. Use the identical launcher and device-selection path as the workload. A probe launched independently may get a different mask.

```cpp
#include <cuda_runtime_api.h>
#include <cstdio>
#include <sched.h>
#include <unistd.h>

int main() {
    int device;
    cudaDeviceProp prop{};
    char bdf[32];
    cpu_set_t cpus;
    if (cudaGetDevice(&device) != cudaSuccess ||
        cudaGetDeviceProperties(&prop, device) != cudaSuccess ||
        cudaDeviceGetPCIBusId(bdf, sizeof bdf, device) != cudaSuccess ||
        sched_getaffinity(0, sizeof cpus, &cpus) != 0)
        return 2;
    std::printf("device=%d bdf=%s uuid=", device, bdf);
    for (unsigned char byte : prop.uuid.bytes) std::printf("%02x", byte);
    std::printf(" cpus=");
    for (int i=0; i<CPU_SETSIZE; ++i)
        if (CPU_ISSET(i, &cpus)) std::printf("%d,", i);
    std::puts("");
}
```

Compile as a C++ source with `nvcc -O2 -o placement placement.cu`. The standalone probe uses the current/default CUDA device. For a launcher exposing all GPUs, explicitly select the application's intended local device in its real initialization code and run the probe logic there; launching this standalone program on every rank would simply report its own default, not prove the application's placement. Use a single-device-visible worker only when that matches your launcher contract. The fixed CPU mask in this snippet is bounded by `CPU_SETSIZE`; on a larger Linux host, use a dynamic affinity mask and reject any incomplete observation.

## 3. Compare the observed map before measuring

Normalize UUID formatting (case, separator and prefix), and compare bus addresses as a secondary join within each host. Build one table with global rank, hostname, local rank, selected UUID, observed CPU set and intended CPU set. Reject missing ranks, duplicate rank keys, unexpected devices and empty CPU masks. A one-rank-per-device contract rejects duplicate physical UUIDs on a host even if every local device index is zero. Require the observed CPU set to be a nonempty subset of its approved allocation; check intended locality separately. If the contract requires exclusive disjoint CPU sets, reject overlap between ranks.

For near/far CPU locality comparison, keep physical GPUs, model, rank count, thread count, batch, input path and MPI/collective settings fixed. Compare two approved CPU mappings in separate bounded runs; observe application-level output, host preprocessing time, copy time and end-to-end step latency. The topology matrix predicts candidate paths, not their measured contribution. For communication qualification use [collective bandwidth tests](/writing/nccl-tests-collective-bandwidth/) and verify output correctness.

## 4. Diagnose a discrepancy

If the GPU identifier is wrong, trace device binding through scheduler selection, environment visibility and the framework's current-device selection. If the CPU mask is wrong, trace the launcher and thread affinity inheritance; an OpenMP or worker-thread affinity can differ from the parent mask, so capture relevant threads in the actual process when necessary. If the map is correct but performance is not, test data locality and contention next instead of changing topology blindly.

Keep the previous launch configuration. Restore it and re-run the map gate when the alternate placement fails. A complete record includes all rank identities and an explicit pass/fail, not a representative rank-zero printout. The acceptance result is specific to the actual allocation and launcher; no GPU/NUMA measurement is claimed for this procedure.

[More in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).

Related engineering method: [NCCL communicator split: qualify child rank identity before reuse](/writing/nccl-communicator-split-rank-identity-qualification/).

Related engineering method: [rocPRIM segmented radix sort: qualify key range and payload ownership](/writing/rocprim-segmented-radix-key-payload-qualification/).
