---
layout: post
title: "Qualify CUDA managed-memory prefetch without mistaking hints for residency"
seo_title: "CUDA Unified Memory: Prefetch Completion, Ownership and Migration Tests"
description: "Distinguish managed-memory capabilities, requested prefetch location, execution completion and observed migration before admitting CPU/GPU phase workloads."
summary: "A bounded handoff procedure tests correct CPU and GPU generations and requires measured migration evidence rather than assuming a preferred device owns every page."
date: "2027-01-01T21:31:39-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cuda-managed-prefetch-phase-handoff-admission/
tags: [CUDA, Unified Memory, Managed Memory, GPUs, Prefetch, Benchmarking, Reliability]
content_type: Technical guide
domain: GPU and accelerator systems
reference_topics: [accelerators, parallel-programming, software-environments, benchmarking, reliability]
---

A scientific simulation or inference preprocessor that alternates work between CPU and GPU may be easier to express with CUDA managed memory than with a pair of explicit staging buffers. A pointer that both processors understand does not mean the pathway has zero transfer cost. A requested prefetch location is especially easy to misinterpret: telemetry can report a preferred GPU while a CPU access or other memory demand affects the actual placement of pages. An architect cannot use such a field as evidence that a working set has remained in high-bandwidth memory.

The reference is **CUDA 12.8.1** [runtime memory management](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__MEMORY.html), [runtime device management](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__DEVICE.html), and the [CUDA C++ programming guide](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-c-programming-guide/index.html). The procedure deliberately uses explicit managed allocations and a device that reports support for concurrent managed access. It does not assert that all system allocations, CPU/GPU pointer forms, coherently attached accelerators or multiprocessor access patterns behave the same way. Only the independent CPU phase ledger below was executed locally; no CUDA device or migration profiling experiment was executed.

## Separate capability, intention, completion and measured behavior

At staging startup, collect the actual allocated device identity, driver and toolkit versions, memory attributes, visible device count, CPU memory configuration, and hardware interconnect. Query the relevant device attributes in the job process; do not infer support from a GPU product name or a device inventory on the login node. In particular CUDA 12.8.1's `cudaMemPrefetchAsync` documentation requires nonzero `cudaDevAttrConcurrentManagedAccess` on the GPU destination and the device associated with the stream. A platform may support managed allocation while failing this particular prefetch recipe's prerequisites.

Record separately any advice supplied to the allocation, the prefetch request destination, the stream and event generation by which ordered work is known to have completed, and the measured transfer or fault behavior under real accesses. Querying `cudaMemRangeAttributeLastPrefetchLocation` for a managed range supplies the last requested explicit prefetch target, not whether it began or completed. It can report `cudaInvalidDeviceId` for a range whose pages do not share that request history. The preferred-location attribute describes advice, not an observation of current locations. Neither field measures pages exclusively present in HBM.

The API also describes page rounding and possible eviction of other managed pages when there is insufficient space. Touching a small subrange may therefore incur work at a different granularity from the useful payload; residency can change after the prefetch completes. A successful synchronization provides an execution-order boundary, not perpetual residency. Some hardware and access configurations support different routing and replication mechanisms. Consult the installed platform's documented memory mode and measure its actual behavior rather than multiplying a pointer size by an assumed migration frequency.

## Use an application ownership contract

For an initial phase-separated implementation, give the CPU access to the array while it initializes and verifies the current generation. When it submits the GPU prefetch and GPU work to the declared stream, the CPU must not read or write that array until the GPU phase and return handoff are complete. Use a stream wait or event synchronization that applies to the intended generation. This conservative contract does not say that hardware can never support safe concurrent access; it avoids uncontrolled simultaneous modification and ambiguous application ordering during the first qualification.

The following local Python state ledger is intentionally a model of **application policy**, not CUDA page ownership or a memory-migration simulation. It tests whether an early phase transition can be mistakenly accepted because a new destination was requested. It also rejects a completion from an old generation.

```python
class Range:
    def __init__(self): self.last_request=None; self.ready="host"; self.pending=None
    def request(self,target,generation):
        assert self.pending is None and target!=self.ready
        self.last_request=target; self.pending=(target,generation)
        self.ready=None
    def confirm(self,target,generation):
        if self.pending!=(target,generation): raise ValueError("wrong completion generation")
        self.ready=target; self.pending=None
    def use(self,target):
        if self.ready!=target: raise ValueError("phase not handed off")
def reject(label,op):
    try: op()
    except ValueError as e: print(f"{label}: {e}")
    else: raise AssertionError("required rejection")
r=Range()
r.request("gpu",1)
print("last requested:",r.last_request)
reject("before event",lambda:r.use("gpu"))
r.confirm("gpu",1);r.use("gpu")
r.request("host",2)
reject("stale event",lambda:r.confirm("gpu",1))
reject("early host read",lambda:r.use("host"))
r.confirm("host",2);r.use("host")
print("two phase handoffs: PASS")
```

Executed locally January 1, 2027 (ET):

```console
$ python um_ledger.py
last requested: gpu
before event: phase not handed off
stale event: wrong completion generation
early host read: phase not handed off
two phase handoffs: PASS
```

For real asynchronous work, bind events to buffer generations rather than a global Boolean ready flag. In a concurrent application, completion and ownership transitions also require correct host-side coordination. A pool of independent buffers can permit safe overlapping work, but each should have the same traceable ownership contract. Do not recycle a range based solely on a timeout if earlier work may still hold references.

## Run a bounded, deterministic accelerator probe

The documented CUDA 12.8.1 probe uses one managed array with 262,144 integer elements (1 MiB of logical values), one nonblocking stream and a completion event. It verifies a distinct output from each of three sequential generations. A GPU kernel processes the whole current array; the host checks every incremented value after the return prefetch and kernel have completed. No kernel relies on an explicit prefetch for numerical correctness. This is a phase-ordering and manageable-capability smoke, not a migration throughput benchmark.

```cuda
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#define CK(x) do { cudaError_t e=(x); if(e!=cudaSuccess) { \
  std::fprintf(stderr,"%s: %s\n",#x,cudaGetErrorString(e)); \
  std::exit(1); } } while(0)
__global__ void add(int *a,int n) {
    for(int i=blockIdx.x*blockDim.x+threadIdx.x;i<n;
        i+=blockDim.x*gridDim.x) a[i]+=7;
}
int main() {
    constexpr int n=262144;
    constexpr size_t bytes=n*sizeof(int);
    CK(cudaSetDevice(0)); // allocation-visible ordinal
    int managed=0,concurrent=0;
    CK(cudaDeviceGetAttribute(&managed,cudaDevAttrManagedMemory,0));
    CK(cudaDeviceGetAttribute(&concurrent,cudaDevAttrConcurrentManagedAccess,0));
    if(!managed || !concurrent) {
        std::puts("required capabilities unavailable");return 2;
    }
    cudaStream_t stream;
    cudaEvent_t done;
    CK(cudaStreamCreateWithFlags(&stream,cudaStreamNonBlocking));
    CK(cudaEventCreateWithFlags(&done,cudaEventDisableTiming));
    int *a=nullptr;
    CK(cudaMallocManaged(&a,bytes));
    bool ok=true;
    for(int g=0;g<3;g++){
        for(int i=0;i<n;i++) a[i]=g*100+(i%13);
        CK(cudaMemPrefetchAsync(a,bytes,0,stream));
        int request=cudaInvalidDeviceId;
        CK(cudaMemRangeGetAttribute(&request,sizeof(request),
                    cudaMemRangeAttributeLastPrefetchLocation,a,bytes));
        std::printf("generation=%d requested GPU ordinal=%d\n",g,request);
        add<<<128,256,0,stream>>>(a,n);
        CK(cudaGetLastError());
        CK(cudaMemPrefetchAsync(a,bytes,cudaCpuDeviceId,stream));
        CK(cudaEventRecord(done,stream));
        CK(cudaEventSynchronize(done));
        for(int i=0;i<n;i++) if(a[i]!=g*100+i%13+7) ok=false;
    }
    CK(cudaFree(a));
    CK(cudaEventDestroy(done)); CK(cudaStreamDestroy(stream));
    std::puts(ok?"all generations correct":"bad result");
    return ok?0:3;
}
```

Save as `managed_handoff.cu` in a private directory on a scheduler-approved isolated GPU. Select GPU_ARCH for the actual allocated architecture and toolkit. This code is a recipe, not a recorded accelerator execution. Keep the allocation bounded and end a failed test process; do not recover by accessing a range with unfinished device work.

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
nvcc --version
nvcc -std=c++17 -O2 -arch="$GPU_ARCH" managed_handoff.cu -o managed_handoff
./managed_handoff
```

The event orders the kernel and return prefetch; the output equality verifies the application phase result. The prefetch attribute is deliberately printed as the request, without making it a residency or speed assertion. To compare an otherwise equivalent demand-paged candidate, remove the two explicit prefetch calls and the request-field query in a separate approved test build, retain the stream completion event after the kernel, and keep the same host and GPU work and correctness checks. Do not add advice and prefetch changes simultaneously. A separate explicit-copy baseline using appropriately synchronized storage can clarify whether convenience or performance motivates managed memory.

## Benchmark the real resource envelope

Once known-answer correctness passes, run representative working-set sizes, access patterns and CPU/GPU phase durations under the same admitted task. Record application phase time from host initialization to accepted output and a supported migration/fault or memory-path profile from the actual tooling release. Record tool and hardware versions, event meaning and limitations, and the distinction between GPU page faults, data transfers, remote access and residency. A memory size snapshot or a preferred location alone cannot distinguish them.

Test both the cold start and repeated steady phase transitions. A prefetch that shifts migration time from a kernel into host staging may improve observed kernel time while leaving accepted task time unchanged. A candidate consuming memory headroom can also displace other live managed working sets. Compare peak runtime allocations and workload admission, and label any host-memory fallback or oversubscription tests separately. Do not deliberately exhaust a shared GPU to learn its failure response; use a dedicated bounded staging envelope.

The release gate requires correct generation results, compatible device and stream behavior, and measured end-to-end performance and memory capacity across the promised workload classes. If managed memory fails that gate, retain the validated explicit transfer path or a previously accepted managed configuration. Restore it in a fresh replacement job and re-run the known-answer checks. Convenience or a successful prefetch request is not a throughput or residency guarantee.

Related methods: [pinned host transfer generation ownership](/writing/pytorch-pinned-transfer-ring-generation-acceptance/), [CUDA stream-ordered memory lifetimes](/writing/cuda-stream-ordered-memory-pool-lifetime-acceptance/) and [GPU peer-memory admission](/writing/gpu-peer-memory-pair-admission-matrix/).
