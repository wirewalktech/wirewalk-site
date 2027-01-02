---
layout: post
title: "Qualify CUDA cooperative grid residency before fusing device-wide phases"
seo_title: "CUDA Cooperative Launch: Grid Residency and Grid-Sync Acceptance"
description: "Validate cooperative-launch limits, grid-stride coverage and phase synchronization against the compiled kernel before comparing fused GPU phases."
summary: "Derive a cooperative grid from the actual kernel's resource usage and prove that smaller resident grids still compute every required element."
date: "2027-01-01T20:36:14-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cuda-cooperative-grid-residency-admission/
tags: [CUDA, GPU, Cooperative Groups, Occupancy, Kernel Fusion, Acceptance]
content_type: Technical guide
domain: GPU and accelerator systems
reference_topics: [accelerators, parallel-programming, benchmarking, reliability, software-environments]
---

Fusing two accelerator phases into one kernel can reduce repeated kernel launches and keep intermediate work within a more tightly integrated implementation. A grid-wide barrier between those phases imposes a different launch constraint from an ordinary CUDA grid. An ordinary kernel can use far more blocks than can reside simultaneously. A cooperative grid that expects its entire participating group to synchronize cannot simply inherit that launch geometry. Adding a software flag in global memory and spinning until every ordinary block arrives is not a safe substitute: some of the participating blocks may never be scheduled while their peers are waiting.

This acceptance procedure targets NVIDIA's **CUDA 12.8.1** [runtime execution control](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__EXECUTION.html), [occupancy API](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__OCCUPANCY.html), and [CUDA C++ programming guide](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-c-programming-guide/index.html#cooperative-groups). It concerns a single-device cooperative launch with a legal grid-wide barrier. It does not cover cross-device synchronization or concurrent GPU tenancy. A grid-stride index coverage oracle ran locally; the executable CUDA recipe below has not been executed on accelerator hardware.

## Qualify the actual compiled kernel

Start with the exact executable and toolkit that the scheduler will launch on a dedicated approved device. Record the driver, toolkit, visible device UUID, compute architecture, kernel binary, compiler flags, problem size, block dimensions, dynamic shared-memory requirement, and whether the actual job is subject to a different supported device configuration. A toolkit advertising cooperative groups is not proof that the allocated device supports the launch.

The runtime's cooperative launch API requires a nonzero `cudaDevAttrCooperativeLaunch` attribute and imposes a maximum number of blocks. The documented ceiling is the maximum active blocks per multiprocessor for the specific kernel and block geometry multiplied by the destination device's multiprocessor count. Query the occupancy function **after** selecting the device. Supply the exact dynamic shared-memory byte count used during launch. A binary update that changes register allocation or static shared memory can alter this bound, as can changing block size or the device. Do not paste a block count derived from one node into a different hardware cohort.

The occupancy answer is a resource model for this launch, not measured throughput, memory bandwidth, scheduling headroom for unrelated jobs or a guarantee of successful execution. The launch can still fail, and the synchronization and data-dependency contract must still be checked. If a block contains threads that have no index in the problem domain, those threads still need to participate in the collective where required. An early return based on an out-of-range element can omit them from a barrier. A logically empty work interval does not necessarily mean an empty collective participant.

## Bound the grid without changing the numerical problem

An ordinary one-thread-per-element launch might require 79 blocks for 10,003 elements at 128 threads per block. Suppose, solely for a synthetic calculation, a device has eight multiprocessors and a compiled kernel is limited to two or four active blocks per multiprocessor. The cooperative limit would be 16 or 32 blocks, not 79. Instead of truncating the field or requiring an unrealistically large simultaneous grid, each thread can visit multiple array indices in a grid-stride loop. All threads then reach a common barrier after that loop finishes.

The independent local arithmetic fixture below checks no duplicate or dropped indices with those illustrative ceilings. It does not calculate actual hardware occupancy or simulate synchronization.

```python
def audit(n,sm,blocks_per_sm,threads,cap):
    blocks=min(cap,sm*blocks_per_sm,(n+threads-1)//threads)
    assert blocks>0
    width=blocks*threads
    visits=[0]*n
    for tid in range(width):
        for i in range(tid,n,width):
            visits[i]+=1
    assert all(v==1 for v in visits)
    ordinary=(n+threads-1)//threads
    return ordinary,blocks,max(visits),sum(visits)
for b in (2,4):
    ordinary,grid,visits,n=audit(10003,8,b,128,128)
    print(f"model blocks/SM={b}: ordinary={ordinary}; cooperative={grid}; covered={n}; max visits={visits}")
    assert ordinary>8*b
```

Executed locally January 1, 2027 (ET):

```console
$ python coop_grid.py
model blocks/SM=2: ordinary=79; cooperative=16; covered=10003; max visits=1
model blocks/SM=4: ordinary=79; cooperative=32; covered=10003; max visits=1
```

The nondivisible element count matters. A configuration tested only with exactly one element per active thread may hide a wrong stride, premature exit or lost tail. Add one-element, smaller-than-grid, nondivisible and large-but-bounded cases. For multidimensional indexing, check global-to-local mapping and halos independently. A grid-stride loop is a partition of an index space; it cannot automatically solve all dependencies between problem tiles.

## A bounded hardware qualification

Run the following documented C++ probe inside a single, dedicated GPU allocation, with the selected device's correct architecture, driver and CUDA toolkit. It initializes an array, synchronizes the whole cooperative grid, then makes each output depend on a neighboring element that might have been initialized by another block. The input values are small deterministic integers, making equality exact. It allocates two approximately 40-KiB arrays. The grid is capped at 128 even when the device supports many more cooperative blocks to keep the exercise small.

```cuda
#include <cuda_runtime.h>
#include <cooperative_groups.h>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <vector>
namespace cg=cooperative_groups;
#define CK(x) do { cudaError_t e=(x); if(e!=cudaSuccess) { \
  std::fprintf(stderr,"%s: %s\n",#x,cudaGetErrorString(e)); \
  std::exit(1); } } while(0)

__global__ void step(int *a,int *b,int n) {
    cg::grid_group g=cg::this_grid();
    int tid=blockIdx.x*blockDim.x+threadIdx.x;
    int stride=gridDim.x*blockDim.x;
    for(int i=tid;i<n;i+=stride) a[i]=i%97;
    g.sync();
    for(int i=tid;i<n;i+=stride) b[i]=a[i]+a[(i+1)%n];
}
int main() {
    CK(cudaSetDevice(0));              // allocation-visible ordinal
    int supported=0, sm=0, per=0, n=10003;
    constexpr int threads=128;
    CK(cudaDeviceGetAttribute(&supported,cudaDevAttrCooperativeLaunch,0));
    if(!supported) { std::puts("unsupported");return 2; }
    CK(cudaDeviceGetAttribute(&sm,cudaDevAttrMultiProcessorCount,0));
    CK(cudaOccupancyMaxActiveBlocksPerMultiprocessor(&per,step,threads,0));
    if(sm<=0 || per<=0) return 3;
    int blocks=std::min({128,sm*per,(n+threads-1)/threads});
    std::printf("SM=%d blocks/SM=%d grid=%d threads=%d\n",
                sm,per,blocks,threads);
    int *a=nullptr,*b=nullptr;
    CK(cudaMalloc(&a,n*sizeof(int)));
    CK(cudaMalloc(&b,n*sizeof(int)));
    void *args[]={&a,&b,&n};
    CK(cudaLaunchCooperativeKernel((const void*)step,dim3(blocks),
                                    dim3(threads),args,0,nullptr));
    CK(cudaDeviceSynchronize());
    std::vector<int> out(n);
    CK(cudaMemcpy(out.data(),b,n*sizeof(int),cudaMemcpyDeviceToHost));
    bool ok=true;
    for(int i=0;i<n;i++)
        if(out[i]!=i%97+((i+1)%n)%97) ok=false;
    CK(cudaFree(a));CK(cudaFree(b));
    std::puts(ok?"correct":"incorrect");
    return ok?0:4;
}
```

Save as `coop_grid.cu` in private scratch. Define GPU_ARCH to an architecture approved for this allocation and toolkit before compilation. Use an external staging job time limit; do not keep a stalled kernel inside a shared production process.

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
nvcc --version
nvcc -std=c++17 -O2 -arch="$GPU_ARCH" coop_grid.cu -o coop_grid
./coop_grid
```

The launch is a qualification, not an attempt to provoke hangs. Negative controls for an insufficient occupancy limit or missing barrier belong in a host-side policy test and numerical oracle, not a forced invalid cooperative launch. A successful launch is not enough: check the entire output and the process exit status after completion. If a real kernel uses additional dynamic shared memory, reproduce that amount in the occupancy call. Record exactly which kernel entry point was queried; occupancy of a neighboring variant is not transferable. Test an incumbent implementation with two separately launched phases and the same data, dtype, precision and required result as an independent comparison.

## Accept performance after verifying residency and correctness

For each candidate block size and compiled specialization, retain the requested grid, computed resource ceiling, actual launch outcome, whole-array numerical error, and observed kernel-completion times. Use an approved profiling pass to inspect resource allocation and the phase critical path. A grid-wide collective can make the slowest block determine the start of the next phase; smaller resident grids may require longer per-thread work loops, and register or shared-memory changes may alter available parallelism. The valid optimal configuration need not be the one with the highest theoretical occupancy.

Measure steady-state completed work and full application time, including launch overhead, data movement, intermediate storage and cold startup, while keeping the real work fixed. If the workload's geometry changes by request class, the release should carry a capability and occupancy record for each promised compiled specialization. Do not rely on a successful warm microbenchmark to claim that larger request shapes fit. A change in kernel build, GPU generation, policy or block configuration triggers requalification.

If the feature or resource ceiling is incompatible, keep the already validated multi-kernel route. Roll back to the known-good executable in a fresh test job rather than executing an invalid grid or altering device policy on a shared host. Promote a fused implementation only when every in-scope geometry completes correctly, production bounds admit it, and the measured end-to-end gain justifies the additional operational contract.

Related methods: [CUDA binary generation qualification](/writing/cuda-fatbin-generation-admission-test/), [CUDA stream-ordered buffer lifetimes](/writing/cuda-stream-ordered-memory-pool-lifetime-acceptance/) and [GPU rank affinity](/writing/gpu-rank-affinity-contract/). Those separate binary compatibility, allocation lifetime and placement; none proves a legal cooperative grid.
