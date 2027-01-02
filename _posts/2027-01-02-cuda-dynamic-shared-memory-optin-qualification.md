---
layout: "post"
title: "CUDA dynamic shared memory: qualify opt-in before admitting a tile"
seo_title: "CUDA shared memory opt-in: validate per-block dynamic allocation"
description: "Test CUDA per-function and device shared-memory limits with explicit opt-in, bounded launch validation and tile correctness before provisioning GPU kernels."
summary: "A modeled size ledger and a small native target procedure separate legal per-block storage, kernel completion, resource residency and accepted throughput."
date: "2027-01-02T06:38:36-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cuda-dynamic-shared-memory-optin-qualification/"
tags: ["CUDA", "GPU Memory", "Kernel Launch", "Tile Geometry"]
content_type: "Technical guide"
domain: "Accelerator kernel resource compatibility"
reference_topics: ["accelerators", "benchmarking", "parallel-programming", "software-environments"]
---

A numerical kernel may choose a larger tile to reuse matrix or stencil data on a GPU rather than issue repeated traffic to global memory. The chosen tile also increases per-block shared-memory use. A binary that compiles successfully on a newer toolkit can still reject a launch with a particular tile, even though the installed accelerator's advertised shared memory per multiprocessor appears generous. A smaller tile may be legal on both systems but change execution time, register pressure, arithmetic order or required synchronization. Before an allocation is represented as deployable GPU capacity, confirm the requested storage, per-function attributes, actual device limits and output correctness for the workload.

The scope here is the conventional CUDA block-level dynamic shared-memory allocation passed as the third kernel launch configuration argument. The [CUDA 12.8.1 C++ programming guide](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-c-programming-guide/index.html) describes architecture-dependent limits and opt-in for larger dynamic allocations. The [runtime execution-control reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__EXECUTION.html) specifies that the sum of static shared-memory usage and the requested function dynamic maximum may not exceed the device's opt-in per-block limit. This is a launch compatibility test, not the same as selecting an occupancy recommendation, and does not establish cluster-shared memory or cooperative grid legality.

## Budget storage at the correct level

The relevant quantities are expressed in **bytes**. Obtain `cudaDevAttrMaxSharedMemoryPerBlock` and `cudaDevAttrMaxSharedMemoryPerBlockOptin` with `cudaDeviceGetAttribute`; these and the per-multiprocessor attribute are described in the pinned [device-management reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__DEVICE.html). Query the actual kernel through `cudaFuncGetAttributes`, after selecting the allocated CUDA device. The [function attributes structure](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/structcudaFuncAttributes.html) distinguishes `sharedSizeBytes`, statically reserved per block, from `maxDynamicSharedSizeBytes`, the function-specific maximum dynamic allocation. Do not substitute the latter for the total shared memory size.

| Quantity | How to use it |
|---|---|
| Static bytes per block | Read for the loaded kernel; compiler output and target may affect it |
| Dynamic bytes requested | Compute from tile dimensions, type size, alignment and scratch layout using checked arithmetic |
| Default per-block limit | Establish whether a larger dynamic allocation requires explicit opt-in |
| Opt-in per-block limit | Bound the sum of static bytes and configured dynamic maximum |
| Function dynamic limit | Read the kernel's effective attribute after configuring it |
| Per-multiprocessor storage | Consider block coexistence and occupancy separately from per-block legality |

An opt-in call uses `cudaFuncSetAttribute(kernel, cudaFuncAttributeMaxDynamicSharedMemorySize, value)`. The preference `cudaFuncAttributePreferredSharedMemoryCarveout` concerns shared memory versus L1 on relevant devices; according to the runtime reference, it is a preference rather than an exact hardware configuration promise. Setting a carveout percentage is not a substitute for setting the dynamic allocation attribute. Opt-in resides at the function/device-context boundary, not a global cluster-wide device capacity record copied from another GPU.

For each kernel specialization, compute the byte count from the true tile and include staging buffers, row padding and multiple pipeline stages, taking care with integer products. An 8-byte element is twice the storage of a 4-byte element, but actual layout may also vary with precision and phase. The caller should derive launch bytes and its dynamic array partition from one versioned layout contract. In-kernel slices must be aligned for their types, without overlapping except where a documented lifetime permits reuse.

## Reproduce the admission arithmetic locally

The following fixture is a policy ledger with deliberately synthetic limits, not a specification for any particular GPU. It applies a conservative guard at an exact function boundary: the pinned function-attribute prose describes launches as smaller than the maximum, so an exact boundary is marked for separate validation instead of assumed portable across a runtime. The model's `optin_configured` flag means a successful explicit configuration has already been observed, not merely attempted. Save as `shared_gate.py`.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Limits:
    static: int
    default_total: int
    optin_total: int
    function_dynamic: int
    optin_configured: bool

def qualify(lim, requested):
    if min(lim.static, lim.default_total, lim.optin_total,
           lim.function_dynamic, requested) < 0:
        return 'INVALID'
    if lim.default_total > lim.optin_total:
        return 'INVALID'
    total = lim.static + requested
    if total > lim.optin_total:
        return 'DEVICE_LIMIT'
    if total > lim.default_total and not lim.optin_configured:
        return 'NEEDS_OPTIN'
    if requested > lim.function_dynamic:
        return 'FUNCTION_LIMIT'
    if requested == lim.function_dynamic:
        return 'BOUNDARY_TEST'
    return 'SIZE_GATE_ONLY'

KiB = 1024
base = Limits(4*KiB, 48*KiB, 96*KiB, 44*KiB, False)
configured = Limits(4*KiB,48*KiB,96*KiB,80*KiB,True)
cases = [
    ('below-default', base, 40*KiB, 'SIZE_GATE_ONLY'),
    ('above-default', base, 64*KiB, 'NEEDS_OPTIN'),
    ('configured', configured, 64*KiB, 'SIZE_GATE_ONLY'),
    ('attribute-cap', configured, 84*KiB, 'FUNCTION_LIMIT'),
    ('total-overflow', configured, 96*KiB, 'DEVICE_LIMIT'),
    ('exact-function', configured, 80*KiB, 'BOUNDARY_TEST'),
]
for name, lim, requested, expected in cases:
    got = qualify(lim, requested)
    assert got == expected
    print(f'{name}: dynamic={requested} total={lim.static+requested} {got}')
```

```console
$ python shared_gate.py
below-default: dynamic=40960 total=45056 SIZE_GATE_ONLY
above-default: dynamic=65536 total=69632 NEEDS_OPTIN
configured: dynamic=65536 total=69632 SIZE_GATE_ONLY
attribute-cap: dynamic=86016 total=90112 FUNCTION_LIMIT
total-overflow: dynamic=98304 total=102400 DEVICE_LIMIT
exact-function: dynamic=81920 total=86016 BOUNDARY_TEST
```

The size gate admits an allocation well below the default without opt-in, identifies a larger request requiring configuration, and distinguishes a function limit from the device limit after including static bytes. A large dynamic allocation alone may appear to fit while its static companion does not. The last row is a deliberate boundary hold. `SIZE_GATE_ONLY` does not predict CUDA launch success or residency; thread limits, registers, block geometry, actual dynamic layout, binary compatibility and other factors can still block it. None of these numbers are physical measurements.

## Prepare a harmless native target check

On an explicitly allocated development device using the pinned toolkit and compatible driver, record `nvcc --version`, `nvidia-smi -L`, runtime and device UUID, kernel binary identity, GPU architecture and actual queried attributes. Reserve less than one MiB for host and device test data, use an isolated process, and allow a short site-controlled deadline. The following native harness is a proposed target test; it has not been compiled or run by the local CPU fixture. It uses a statically allocated staging array and dynamically allocated words. All dynamic words are written and copied to global memory, then compared on the host, so a launch that silently omits any logical element or reads stale shared state does not count as success. Distinct launch salts can help catch stale outputs in repeated trials.

Save it as `shared_probe.cu`.

```cpp
#include <cuda_runtime.h>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

static void ck(cudaError_t e) {
    if (e != cudaSuccess) {
        std::cerr << cudaGetErrorString(e) << "\n";
        std::exit(2);
    }
}

__global__ void probe(unsigned *out, size_t words, unsigned salt) {
    __shared__ unsigned fixed[128];
    extern __shared__ unsigned temp[];
    unsigned t = threadIdx.x;
    fixed[t] = t + salt;
    __syncthreads();
    for (size_t i = t; i < words; i += blockDim.x)
        temp[i] = (unsigned(i) ^ salt) + fixed[(t + 1) % 128];
    __syncthreads();
    for (size_t i = t; i < words; i += blockDim.x)
        out[i] = temp[i];
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;  // requested bytes, 0=default or 1=opt in
    char *end = nullptr;
    auto raw = std::strtoull(argv[1], &end, 10);
    if (end == argv[1] || *end || raw == 0 || raw > 256*1024 ||
        raw % sizeof(unsigned)) return 2;
    if (std::string(argv[2]) != "0" && std::string(argv[2]) != "1")
        return 2;
    int requested = int(raw);
    int dev = 0, ordinary = 0, optin = 0;
    cudaFuncAttributes a{};
    ck(cudaGetDevice(&dev));
    ck(cudaDeviceGetAttribute(&ordinary, cudaDevAttrMaxSharedMemoryPerBlock, dev));
    ck(cudaDeviceGetAttribute(&optin, cudaDevAttrMaxSharedMemoryPerBlockOptin, dev));
    ck(cudaFuncGetAttributes(&a, probe));
    size_t total = a.sharedSizeBytes + size_t(requested);
    std::cout << "static=" << a.sharedSizeBytes
              << " default=" << ordinary << " optin=" << optin
              << " dynamic_attr=" << a.maxDynamicSharedSizeBytes
              << " requested=" << requested << "\n";
    if (a.maxThreadsPerBlock < 128 || total > size_t(optin))
        return 1;
    if (total > size_t(ordinary) && std::string(argv[2]) == "0")
        return 1;
    if (std::string(argv[2]) == "1") {
        // Leave a word of headroom below the configured cap.
        if (total + sizeof(unsigned) > size_t(optin)) return 1;
        ck(cudaFuncSetAttribute(probe, cudaFuncAttributeMaxDynamicSharedMemorySize,
                                requested + sizeof(unsigned)));
        ck(cudaFuncGetAttributes(&a, probe));
    }
    if (requested >= a.maxDynamicSharedSizeBytes) return 1;
    std::cout << "effective_dynamic_attr=" << a.maxDynamicSharedSizeBytes << "\n";
    size_t words = raw/sizeof(unsigned);
    unsigned *d = nullptr;
    ck(cudaMalloc(&d, size_t(requested)));
    for (unsigned salt : {7u, 19u}) {
        ck(cudaMemset(d, 0xff, size_t(requested)));
        probe<<<1,128,requested>>>(d, words, salt);
        ck(cudaGetLastError());
        ck(cudaDeviceSynchronize());
        std::vector<unsigned> got(words);
        ck(cudaMemcpy(got.data(), d, size_t(requested), cudaMemcpyDeviceToHost));
        for (size_t i = 0; i < words; ++i)
            if (got[i] != ((unsigned(i) ^ salt) + ((i%128+1)%128) + salt))
                return 1;
    }
    ck(cudaFree(d));
    std::cout << "two generations matched\n";
    return 0;
}
```

Compile and run the three target controls in isolation, selecting architecture flags if needed:

```bash
nvcc -O2 shared_probe.cu -o shared_probe
./shared_probe 8192 0
./shared_probe 65536 0
./shared_probe 65536 1
```

The 64 KiB request is a comparison, not a promised supported launch. Some devices cannot admit it. Exit 1 means held by the policy or known-answer comparison; exit 2 means invalid arguments or API failure; exit 0 means the test generation matched and cleanup succeeded. Investigate the emitted queried limits before selecting a meaningful above-default request for the actual device. Never force an intentionally illegal allocation just to trigger a launch failure; the host checks decline unsafe or unsupported cases. Keep exact upper-bound probes as isolated additional tests only when the pinned API and site policy support them.

## Move from legality to usable capacity

Once the independent probe works, capture static and dynamic bytes for the actual tiled computation. Repeat the test with known-answer data crossing tile boundaries and partial tiles; validate output against a trusted implementation and the application's precision and error policy. Inspect the loadable kernel specialization, effective function attributes, registers and block size for every deployed device cohort. `cudaOccupancyMaxActiveBlocksPerMultiprocessor` with the exact kernel, block size and dynamic bytes can inform potential residency; it is not a concurrency or throughput measurement. If a larger tile fits but only one block can reside where multiple smaller blocks could run, measure the actual kernel and compare useful result throughput, latency and energy at representative sizes. Include memory movement, edge handling and setup, not only the selected tile's inner loop.

The procurement acceptance record should separate incompatible geometry, launch failure, completed incorrect work and completed accepted work. Keep a previously validated smaller tile or alternate algorithm as the rollback until a new specialization qualifies. If a shared memory policy needs to change, drain that isolated worker's in-flight kernel generations before modifying function configuration and restoring its tested policy. Do not reset another user's GPU. See [HIP occupancy and grid coverage qualification](/writing/hip-occupancy-grid-coverage-qualification/) for why resource-informed geometry still needs full logical coverage, and [GPU clock event triage](/writing/gpu-clock-event-triage/) for performance measurement context.
