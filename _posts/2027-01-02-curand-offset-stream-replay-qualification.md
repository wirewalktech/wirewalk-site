---
layout: "post"
title: "cuRAND offset and stream replay: qualify GPU ensemble sample ownership"
seo_title: "cuRAND GPU replay: qualify generator offsets and stream ownership"
description: "Validate cuRAND generator settings, absolute offsets, completion and retry ownership before trusting a partitioned GPU Monte Carlo ensemble."
summary: "An executed index-ledger fixture and a bounded CUDA device test distinguish logical sample coverage from actual random sequence reproduction."
date: "2027-01-02T06:38:36-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/curand-offset-stream-replay-qualification/"
tags: ["CUDA", "cuRAND", "Monte Carlo", "Reproducibility"]
content_type: "Technical guide"
domain: "Accelerated random generation and ensemble replay"
reference_topics: ["accelerators", "benchmarking", "parallel-programming", "reliability"]
---

Scientific simulation fleets often partition random variates into chunks, process them on different GPUs, and recover failed chunks from an application checkpoint. Tracking only a common seed is not a replay contract. Distribution choice, generator family, ordering policy, absolute sequence offset, stream completion and the application-level mapping of random samples to logical tasks can all affect the result. A retry may appear statistically reasonable while using a previously counted segment or a different part of a sequence. In a risk simulation, molecular model or uncertainty-propagation pipeline, the resulting duplicated work can invalidate stated confidence intervals.

The [cuRAND host API overview for CUDA Toolkit 12.8.1](https://docs.nvidia.com/cuda/archive/12.8.1/curand/host-api-overview.html) separates generator type, seed, offset and ordering. Here "host API" means API calls from host code; `curandCreateGenerator` configures a GPU generator, while `curandCreateGeneratorHost` creates a CPU-side generator. They do not license passing one memory type to the other. For the target procedure below, use GPU generators of type `CURAND_RNG_PSEUDO_PHILOX4_32_10` and raw 32-bit integer output via `curandGenerate`. Only after qualifying this one generation contract should the test be extended to another distribution or generator.

## Record the separate identities

The pinned [cuRAND host function reference](https://docs.nvidia.com/cuda/archive/12.8.1/curand/group__HOST.html) defines the offset setter in terms of an absolute position, rather than an increment from the current generator state. The host overview describes skipping ahead in the sequence and notes that the offset feature is not available for MTGP32 and MT19937. Generator ordering determines placement of results in memory. Default or best ordering can change across library releases or depend on generator and hardware; the overview explicitly documents different ordering behavior by type. Choose explicit `CURAND_ORDERING_PSEUDO_LEGACY` for this pinned Philox trial, log the setting and vendor compatibility constraints, and still verify that the deployed combination produces the intended sequence. Do not interpret a timing advantage for a different ordering as evidence of identical outputs.

Define a run cohort before assigning work. For raw 32-bit values an example ownership unit is a half-open logical interval [offset, offset + count). Every interval belongs to exactly one immutable task slot for that cohort. Replay of the same slot uses the same generator settings and target interval; completion of a retry supersedes an incomplete attempt, not an already accepted result. On an actual simulation, the task boundary may be a trajectory or independent ensemble replicate needing many generated values instead of one raw integer. Document how variates are assigned to it.

| Field | Why it must survive a checkpoint |
|---|---|
| Cohort and immutable task ID | Identifies the logical result that is being retried |
| Generator family, library version, seed and ordering | Identifies the random generation policy independently of physical scheduling |
| Generation API, distribution parameters and precision | Raw integer output is not interchangeable with transformed variates |
| Absolute offset and generated count | Makes intervals comparable to the canonical planned coverage |
| Device, stream, buffer generation and completion status | Distinguishes a submitted generation from valid consumable data |
| Accepted-output identity and digest | Permits a duplicate or corrupted completion to be rejected |

Physical GPU ordinal is not a durable logical task ID: after node failure or scheduler reallocation, the same device ordinal can map to another device. A persistent task-to-offset plan makes completion order independent of logical placement and permits comparisons across placement. Use checked arithmetic for interval ends and verify generation offsets fit the vendor-defined type; do not wrap an unsigned integer at the end of the sequence.

## Exercise the interval gate independently

This pure-Python fixture uses integer positions as sample labels. It exercises ownership and retry ordering only; it does not implement Philox, model the cuRAND internal state, produce random values or measure hardware. Save it as `rng_ledger.py`.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Segment:
    task: str
    offset: int
    count: int

def cover(parts, n):
    cursor = 0
    seen = set()
    for s in sorted(parts, key=lambda s: (s.offset, s.task)):
        if s.task in seen or s.count <= 0 or s.offset != cursor:
            return False
        seen.add(s.task)
        cursor += s.count
        if cursor > n:
            return False
    return cursor == n

# Hash-free index labels; these are NOT pseudo-random samples.
def labels(parts):
    return [i for s in sorted(parts, key=lambda s: s.offset)
            for i in range(s.offset, s.offset + s.count)]

plan = [Segment('A', 0, 8), Segment('B', 8, 4), Segment('C', 12, 8)]
retry = [plan[2], plan[0], plan[1]]
overlap = [plan[0], Segment('B', 4, 4), plan[2]]
gap = [plan[0], Segment('B', 9, 3), plan[2]]
duplicate = plan + [plan[1]]
for name, p in [('original',plan), ('out_of_order',retry),
                ('overlap',overlap), ('gap',gap), ('duplicate',duplicate)]:
    ok = cover(p, 20)
    print(name, 'ACCEPT' if ok else 'HOLD')
    if ok:
        assert labels(p) == list(range(20))
assert cover(plan, 20) and cover(retry, 20)
assert not any(cover(p, 20) for p in (overlap,gap,duplicate))
```

```console
$ python rng_ledger.py
original ACCEPT
out_of_order ACCEPT
overlap HOLD
gap HOLD
duplicate HOLD
```

Sorting returned tasks by immutable offset recovers the original contiguous sequence regardless of arrival order. Duplicate, overlapping and gapped intervals are rejected. The fixture deliberately rejects two entries with the same task ID; a real attempt ledger can record every attempt but the final accepted map must contain at most one entry for that task. Preserve provenance for failed attempts, rather than retroactively deleting them. Also check actual output length and digest before advancing final commit state. A coverage-only pass proves no missing or repeated positions according to the submitted ledger, not that the device generator produced the expected numbers.

## Execute the native sequence comparison on a test device

Use an explicitly allocated development GPU, a pinned CUDA 12.8.1 toolchain and a driver compatible with the installed build. Record CUDA runtime/driver versions, `curandGetVersion`, GPU UUID and architecture, generator family, ordering and code digest. Do not interact with another job's state or change global GPU settings. The following native comparison is a bounded target test proposed for a GPU environment; it was not compiled or executed by the local CPU fixture. It uses three 1024-element segments to test aligned but relatively small partitions. For systems on which a partition comparison fails, record the observed difference and hold that proposed partition contract; then change only one variable in the next explicitly labeled experiment.

Save as `offset_compare.cu` in scratch.

```cpp
#include <cuda_runtime.h>
#include <curand.h>
#include <cstdlib>
#include <iostream>
#include <vector>
#include <algorithm>

static void ck(cudaError_t s) {
    if (s != cudaSuccess) {
        std::cerr << cudaGetErrorString(s) << "\n";
        std::exit(2);
    }
}
static void ck(curandStatus_t s) {
    if (s != CURAND_STATUS_SUCCESS) {
        std::cerr << "curand status " << int(s) << "\n";
        std::exit(2);
    }
}
static std::vector<unsigned int> draw(unsigned long long offset,
                                      size_t count) {
    curandGenerator_t gen;
    cudaStream_t stream;
    unsigned int *d = nullptr;
    ck(cudaStreamCreateWithFlags(&stream, cudaStreamNonBlocking));
    ck(cudaMalloc(&d, count * sizeof(unsigned int)));
    ck(curandCreateGenerator(&gen, CURAND_RNG_PSEUDO_PHILOX4_32_10));
    ck(curandSetPseudoRandomGeneratorSeed(gen, 827ULL));
    ck(curandSetGeneratorOrdering(gen, CURAND_ORDERING_PSEUDO_LEGACY));
    ck(curandSetGeneratorOffset(gen, offset));
    ck(curandSetStream(gen, stream));
    ck(curandGenerate(gen, d, count));
    ck(cudaStreamSynchronize(stream));
    std::vector<unsigned int> h(count);
    ck(cudaMemcpy(h.data(), d, count*sizeof(unsigned int),
                  cudaMemcpyDeviceToHost));
    ck(curandDestroyGenerator(gen));
    ck(cudaFree(d));
    ck(cudaStreamDestroy(stream));
    return h;
}

int main() {
    int version = 0;
    ck(curandGetVersion(&version));
    std::cout << "curand_version=" << version << "\n";
    constexpr size_t step = 1024;
    auto all = draw(0, 3*step);
    for (int i : {2, 0, 1}) {
        auto part = draw(i*step, step);
        bool ok = std::equal(part.begin(), part.end(),
                             all.begin()+i*step);
        std::cout << "segment=" << i << " equal=" << ok << "\n";
        if (!ok) return 1;
    }
    return draw(step, step) ==
           std::vector<unsigned int>(all.begin()+step,
                                     all.begin()+2*step) ? 0 : 1;
}
```

Build and run only inside the allocated target environment, using the appropriate CUDA target flags for the local toolchain if needed:

```bash
nvcc --version
nvidia-smi -L
nvcc -O2 offset_compare.cu -lcurand -o offset_compare
./offset_compare
```

The acceptance condition is a successful process and equality for every segment and the retry, not particular generated numbers published in advance. The simple harness exits on failure and the operating system/driver cleans up its isolated process resources; a persistent service should use checked ownership-aware cleanup rather than process-wide exit. Any allocation failure, asynchronous runtime error, unsupported ordering, differing sequence or unresolved version mismatch blocks this cohort's configured policy. Preserve the output and try a fresh isolated process with a separately identified revision rather than continuing with a generator in unknown state.

## Do not benchmark an unfinished buffer

Generation calls enqueue work; binding a stream does not establish that consumers in another stream see the result. The vendor's host overview warns about asynchronous generation and describes using synchronization or stream/event management for consumers. The serial target test synchronizes each generator stream before host comparison. A concurrent pipeline should record a new event after generation on the producing stream, wait on it in the consumer stream, and retain the buffer, event and generator state until all dependent work has completed. Do not destroy them or reset an active generator's offset and submit another generation before the previous operation's documented lifetime is satisfied. Use an independently owned generator per host worker and disjoint outputs; the pinned host overview documents restrictions on multi-threaded use and MT19937.

Measure both cold creation and steady-state generation separately, including state setup. A generator newly constructed for every tiny retry may have different setup costs from a persistent generator. A check that hashes copied data before the producer event completes may hash an old or incomplete generation; keep generation identity coupled to the observed completion.

Tile-size or process-count changes alter work placement but must not silently alter logical identity. Test multiple offsets and counts including chunk boundaries, restart after a saved subset and re-ordered completion, with the same raw comparison and a bounded failure policy. Do not generalize raw integer counts to normal, lognormal or rejection-based algorithms: distribution transforms and different APIs have their own sample-count restrictions and state-consumption behavior, and the host reference notes possible numerical variation across versions for transformed output. Exact raw replay also does not constitute a statistical-quality test. Check the actual distribution and domain quantity, e.g. estimator bias and accepted sample count, with a declared tolerance, method and independent seeds.

When reporting capacity, count offered logical tasks, terminal failures, accepted tasks and duplicate attempts separately; use the accepted logical sample count and end-to-end elapsed time as the useful-work denominator. Retain the previous generation contract until a new one validates on each admitted runtime and device group. See [reproducibility is not GPU correctness](/writing/reproducibility-is-not-gpu-correctness/) for why replay alone is insufficient and [CUDA stream priority latency qualification](/writing/cuda-stream-priority-latency-bound-qualification/) for the readiness and completion boundary in a mixed workload.
