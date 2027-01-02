---
layout: post
title: "Accept CUDA stream-ordered memory pools only after proving every buffer lifetime"
seo_title: "CUDA cudaMallocAsync: Cross-Stream Lifetime and Pool Residency Tests"
description: "Validate allocation, kernel and transfer ordering with explicit event edges, then measure pool residency separately from useful device memory."
summary: "Qualify cudaMallocAsync and cudaFreeAsync across streams before tuning pool reuse or quoting accelerator capacity."
date: "2027-01-01T19:31:30-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cuda-stream-ordered-memory-pool-lifetime-acceptance/
tags: [GPU, CUDA, Memory Pools, Streams, Reliability, Benchmarking]
content_type: Technical guide
domain: GPU and accelerator systems
reference_topics: [accelerators, software-environments, ai-training, ai-inference, reliability, benchmarking]
---

An accelerator service that switches from ordinary allocations to stream-ordered memory allocation can remove unnecessary boundaries between work submission and memory reuse. That does not make the lifetime of a returned pointer independent of accelerator work. A producer can allocate and fill a device buffer on one stream, a consumer can read it on a different stream, and a cleanup path can recycle it while the consumer still needs it. A fast allocator in this arrangement merely accelerates the opportunity for an invalid result.

This guide targets the **CUDA 12.8.1 runtime**. The [stream-ordered memory allocator reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__MEMORY__POOLS.html) defines the allocation and free as ordered operations: each asynchronous use must be contained by their execution interval. A returned pointer alone does not establish that interval. Unsupported devices can be identified by querying `cudaDevAttrMemoryPoolsSupported`. The procedure here excludes CUDA Graph capture, interprocess pools and multi-device peer access; those require separate release contracts. No CUDA hardware was available for local execution; the small dependency audit below was actually executed.

## Make allocation ownership part of the work graph

Start with a dedicated accelerator, compatible driver and a matching toolkit. Record the physical device UUID and compute capability, the application and toolkit builds, and whether the real application uses its own pool or a default device pool. Capture the pool settings rather than assuming default behavior across releases. The API allows the allocator to consider stream dependencies and to introduce internal dependencies for reuse. These options do not supply missing memory-use dependencies in the application's own logic.

For each pointer generation, establish which commands allocate it, write it, read it and release it. When streams differ, either the host must establish completion order or explicit stream dependencies must do so. The event used to publish the allocation and the event used to protect the free are different barriers. Here's the intended order for a one-producer, one-consumer test:

| Stream A | Stream B |
|---|---|
| allocate; initialize | |
| record ready | wait ready; read into host destination |
| wait done; free | record done |

The same reasoning applies to a kernel from a library using a different caller-supplied stream. A reference count dropping to zero on the CPU is not proof that a previously enqueued GPU use has finished. If multiple consumers participate, retirement must wait for **every** final use. A single fence per pointer can work only if the fence is downstream of them all. Capture cancellations, inference errors and batch timeouts in the same lifetime accounting as successful work; these paths are particularly likely to retire storage too early.

## A documented staging probe

Use an empty private directory and a disposable test process. This C++ CUDA 12.8.1 recipe allocates only 4 KiB of useful device data, not the pool's total backing allocation. It uses two nonblocking streams to avoid depending on legacy default-stream ordering. An event after initialization orders the second stream, then an event after the asynchronous device-to-host copy orders release. The host reads the pinned destination only after the dependent first stream completes. The [event reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__EVENT.html) and [stream reference](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__STREAM.html) document the relevant APIs.

```cuda
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#define CK(x) do { cudaError_t e=(x); if(e!=cudaSuccess) { \
    std::fprintf(stderr,"%s: %s\n",#x,cudaGetErrorString(e)); \
    std::exit(1); } } while(0)

int main() {
    CK(cudaSetDevice(0));  // job-visible ordinal, not host index
    int supported=0;
    CK(cudaDeviceGetAttribute(&supported,cudaDevAttrMemoryPoolsSupported,0));
    if(!supported) { std::puts("unsupported"); return 2; }
    constexpr size_t n=4096;
    cudaStream_t a,b;
    cudaEvent_t ready,done;
    void *p=nullptr,*host=nullptr;
    CK(cudaStreamCreateWithFlags(&a,cudaStreamNonBlocking));
    CK(cudaStreamCreateWithFlags(&b,cudaStreamNonBlocking));
    CK(cudaEventCreateWithFlags(&ready,cudaEventDisableTiming));
    CK(cudaEventCreateWithFlags(&done,cudaEventDisableTiming));
    CK(cudaMallocHost(&host,n));

    CK(cudaMallocAsync(&p,n,a));
    CK(cudaMemsetAsync(p,0x3c,n,a));
    CK(cudaEventRecord(ready,a));
    CK(cudaStreamWaitEvent(b,ready,0));
    CK(cudaMemcpyAsync(host,p,n,cudaMemcpyDeviceToHost,b));
    CK(cudaEventRecord(done,b));
    CK(cudaStreamWaitEvent(a,done,0));
    CK(cudaFreeAsync(p,a)); p=nullptr;
    CK(cudaStreamSynchronize(a));

    bool ok=true;
    for(size_t i=0;i<n;i++)
        if(static_cast<unsigned char*>(host)[i]!=0x3c) ok=false;
    cudaMemPool_t pool;
    CK(cudaDeviceGetMemPool(&pool,0));
    std::uint64_t reserved=0,used=0;
    CK(cudaMemPoolGetAttribute(pool,cudaMemPoolAttrReservedMemCurrent,&reserved));
    CK(cudaMemPoolGetAttribute(pool,cudaMemPoolAttrUsedMemCurrent,&used));
    std::printf("fixture=%s reserved=%llu used=%llu\n",ok?"PASS":"FAIL",
        static_cast<unsigned long long>(reserved),
        static_cast<unsigned long long>(used));
    CK(cudaFreeHost(host));
    CK(cudaEventDestroy(ready)); CK(cudaEventDestroy(done));
    CK(cudaStreamDestroy(a)); CK(cudaStreamDestroy(b));
    return ok ? 0 : 3;
}
```

Save as `pool_order.cu` and run under the intended allocation.

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
nvcc --version
nvcc -std=c++17 -O2 pool_order.cu -o pool_order
./pool_order
```

A pass requires the expected bytes and no CUDA errors. Repeat with production-like buffer size classes and actual producer/consumer kernels, within preapproved memory and runtime bounds. Recycle generations with a distinct sequence value for each in the real probe; identical values can conceal old-generation reads. Add canaries to adjacent *valid allocated* regions if the application owns them. Do not remove ordering edges on a real GPU as a negative control: the result is undefined behavior and a test that happens to pass cannot certify the invalid design.

## Test missing dependencies without an unsafe GPU run

The following independent Python audit models declared ordering edges only. This is neither a CUDA simulator nor a proof that edges are recorded by application code. It confirms that a review artifact detects two missing dependencies. It is run on a CPU, with no accelerator access.

```python
from collections import defaultdict
def audit(edges):
    graph = defaultdict(set)
    for a, b in edges:
        graph[a].add(b)
    def precedes(a,b):
        seen, todo = set(), list(graph[a])
        while todo:
            k = todo.pop()
            if k == b: return True
            if k not in seen:
                seen.add(k); todo.extend(graph[k])
        return False
    uses = ["fill", "copy"]
    return [f"{u}: {bad}" for u in uses for bad,ok in
            [("allocation missing",precedes("alloc",u)),
             ("free not ordered",precedes(u,"free"))] if not ok]
base = [("alloc","fill"),("fill","ready"),("ready","copy"),
        ("copy","done"),("done","free"),("ready","free")]
for name,edges in [("complete",base),
                  ("missing_free_wait",[e for e in base if e!=("done","free")]),
                  ("missing_ready_wait",[e for e in base if e!=("ready","copy")])]:
    bad = audit(edges)
    print(f"{name}: {bad or 'PASS'}")
    assert (not bad)==(name=="complete")
```

Executed locally January 1, 2027 (ET):

```console
$ python pool_order.py
complete: PASS
missing_free_wait: ['copy: free not ordered']
missing_ready_wait: ['copy: allocation missing']
```

A real trace must account for the events as actually recorded, not merely a planned diagram: an event recorded too early, an event object reused for another request or a cleanup callback executing in another context can invalidate an otherwise sound design. If the code cannot identify the events by buffer generation, add that observability before proceeding. The synthetic checker is a useful negative control for review, not a substitute for tracing.

## Treat pool consumption as a capacity ledger

The [CUDA runtime attribute definitions](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__TYPES.html) distinguish backing memory reserved by a pool from memory in current use. Record `ReservedMemCurrent`, `UsedMemCurrent` and relevant high-water attributes, as well as process and device totals, at comparable boundaries. Reserved minus used is not necessarily immediately available to arbitrary other consumers. It measures the difference within that pool, not cross-process free capacity. Allocator overhead, graph pools, memory maintained by other libraries and display or management allocations may be outside it.

Make one pool setting change at a time in a new private process. In particular, a release threshold specifies an amount of reserved memory the allocator tries to retain before attempting to release memory on a synchronization call; it is not a hard reservation guarantee or an admission quota. Record the settings and compare residual backing after an identical synchronized wave, but also compare unsynchronized steady-state peaks from the workload. A trim and repeated forced synchronization in the middle of a timed run change the workload. Distinguish warm reuse, cold startup, and pressure recovery. Capture the application's completed correct results per second and latency distribution under the same admitted request mix; allocation throughput alone is not useful throughput. Avoid deliberately exhausting a shared GPU with an oversized negative test.

Accept the pool configuration only when the explicit lifetime ledger is validated, repeated data checks and error accounting pass, the memory headroom fits the deployment's process and service-class model, and performance meets the agreed objective. If a staged release fails, stop admitting new work into that process, drain safely according to the incumbent service's policy, and return to the previously validated allocator configuration in a replacement test process. Verify again rather than changing pool settings in an arbitrary active job. Do not market a smaller synchronized residual as more purchasable capacity until the concurrency and failure envelope have been measured.

Related methods: [PyTorch allocator OOM forensics](/writing/pytorch-gpu-allocator-oom-forensics/), [CUDA Graph buffer ownership](/writing/pytorch-cuda-graph-replay-buffer-contract/) and [accepted GPU-hour cost denominators](/writing/model-hpc-gpu-hour-cost-denominators/). The pool here concerns stream-ordered CUDA allocations independently of framework caching or graph replay.

Related engineering method: [Qualify cuBLAS scalar pointer modes and asynchronous lifetime before optimized solver admission](/writing/cublas-pointer-mode-scalar-lifetime-acceptance/).

Related engineering method: [Qualify CUDA IPC allocation generations and importer ownership](/writing/cuda-ipc-export-generation-ownership-acceptance/).

Related engineering method: [Qualify CUDA event timing against work and generation boundaries](/writing/cuda-event-timing-generation-qualification/).

Related engineering method: [Qualify CUDA persisting L2 windows under concurrent workloads](/writing/cuda-persisting-l2-window-concurrency-qualification/).

Related engineering method: [Qualify CUDA virtual memory mappings before reusing an address](/writing/cuda-virtual-memory-map-access-generation-qualification/).

Related engineering method: [Qualify cuSPARSE SpMV preprocessing by descriptor and buffer generation](/writing/cusparse-spmv-preprocess-buffer-qualification/).
