---
layout: "post"
title: "rocPRIM segmented radix sort: qualify key range and payload ownership"
seo_title: "rocPRIM segmented radix sort: qualify key bits, boundaries and payloads"
description: "Validate segmented GPU sorting with explicit offset ownership, stable payload identity, selected radix bits and device completion before admitting irregular HPC pipelines."
summary: "An executed stable-sort oracle exposes key-bit truncation and invalid segment boundaries and defines a bounded native ROCm comparison."
date: "2027-01-02T07:33:42-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/rocprim-segmented-radix-key-payload-qualification/"
tags: ["ROCm", "rocPRIM", "GPU sorting", "Irregular workloads", "Correctness"]
content_type: "Technical guide"
domain: "Accelerated segmented key-value sorting"
reference_topics: ["accelerators", "benchmarking", "parallel-programming", "reliability"]
---

A particle neighbor list, sparse graph frontier or simulation mesh partition may carry an irregular collection of key-value records. Instead of launching one sort per region, an application can put many regions into a packed array and use a segmented sort. This can be a sensible way to combine small independent sorting tasks on a GPU. But the optimized representation has its own failure modes: a region may start at the wrong offset, a selected radix-bit interval may no longer cover future keys, or the key order may appear correct while payload ownership is corrupted. Testing that all returned keys are sorted is insufficient, particularly when duplicate keys are common.

The [rocPRIM device sort reference for ROCm 6.4.3](https://rocm.docs.amd.com/projects/rocPRIM/en/docs-6.4.3/device_ops/sort.html#id4) specifies the separate-input/output overload of `rocprim::segmented_radix_sort_pairs`. It takes arrays of keys and values, the total size, segment count, independent begin/end offset ranges, and optional bit interval and HIP stream. The reference documents ascending key order within non-overlapping segments and ties retaining their relative order. It also describes the null temporary-storage query and preservation of inputs for this overload. The qualification here fixes unsigned 32-bit integer keys and immutable unsigned integer payload IDs. It does not transfer the same bit-mask interpretation to signed keys, floating-point encodings, custom decomposers or other sort APIs.

## Treat offsets as a separate input contract

Represent segment boundaries as a monotone prefix-offset vector over the complete record array, with exactly S+1 entries for S segments, beginning at 0 and ending at the number of records. For segment i, its half-open interval is [offset[i], offset[i+1]). The native call receives pointers to the first S offsets and the same array shifted by one entry. This is a strict no-gap, no-overlap form of the general segmented API, chosen because every offered record in this pipeline must be owned by exactly one region.

Host validation should check the lengths, types and arithmetic before allocating or copying to devices. The native API's count parameters are unsigned integers in the pinned version; ensure the total record count and region count fit those parameters. The offset type and allocated array also need adequate width for the final record index. For extremely large inputs, partition the job into explicitly owned smaller rocPRIM calls rather than allowing truncation or wrapping during casts. If the application permits empty regions, retain their IDs and test their behavior independently; the small positive native case below uses only nonempty regions.

```text
region 0: [0,4)   | region 1: [4,9)
input keys:       22  4 20  6 | 31 15  7 15  2
unique payload:    A  B  C  D |  E  F  G  H  I
full key sort:     B  D  C  A |  I  G  F  H  E
                   retained region ownership, duplicate key 15 -> F,H
```

If region identity is central to correctness, validating a sorted whole-array permutation does not suffice. It is possible to return every record exactly once, and in plausible sorted order, while swapping records between regions. For a true region-preserving operation, compare payload IDs within each interval, their corresponding original keys, and the ordering of ties. Given equal keys F and H, a stable ascending sort preserves F before H, even though both have key 15. Record order may differ after migration from an older algorithm that was not stable; qualify downstream deterministic expectations using the actual promised sort behavior.

## Choose radix bits from the actual admitted key domain

The library supports restricting compared bits when the integer key domain permits it. For a full unsigned 32-bit key order the simple baseline is [0,32). If a workload assumes keys fit within b low bits and excludes all higher bits, then [0,b) can yield the same order only under an appropriate domain invariant. A new dataset with higher bits may still sort according to the selected low-bit value, not its entire intended key value.

For example, 22 and 6 share the same low four bits (binary 0110), while 20 and 4 share binary 0100. Sorting only four low bits changes relative positions compared with sorting full unsigned keys. For this application, use full key order by default. Allow a smaller interval only when a checked precondition establishes that the omitted bits cannot distinguish any keys in the admitted domain (for example, every unsigned key is below 2^b when beginning at bit zero). If the real application explicitly sorts by a field within a packed composite key, the comparator itself changes: document it as a different result contract, not a drop-in throughput optimization.

The gate must establish:

| Identity | Check |
|---|---|
| Input records | Immutable logical payload IDs tied to original keys and segment IDs |
| Segment roster | Exactly one owner per record, valid offsets, known empty-segment policy |
| Integer representation | Exact width, signedness, selected bit interval and count conversion |
| Sort output | Keys and paired payload IDs satisfy the per-segment comparator and permutation |
| Relative ties | Equivalent keys preserve original input order for the selected comparator |
| Workspace and completion | Queried temporary size, disjoint buffers for this overload, checked stream completion |

## Run an independent host oracle

The fixture below uses Python stable sorting over selected unsigned-key bit masks. Its inputs are synthetic. It compares expected key-payload permutations for full-width and low-four-bit ordering, then rejects a nonmonotone offset vector before attempting any sort. It does not call rocPRIM or measure accelerator sorting. Save as `segment_gate.py`.

```python
def sort_fixture(keys, ids, offsets, begin, end):
    if not (0 <= begin < end <= 32 and offsets[0] == 0
            and offsets[-1] == len(keys) == len(ids)
            and len(set(ids)) == len(ids)
            and all(a <= b for a,b in zip(offsets,offsets[1:]))):
        return None
    mask = (1 << (end-begin)) - 1
    result = []
    for a,b in zip(offsets,offsets[1:]):
        result.extend(sorted(zip(keys[a:b],ids[a:b]),
                      key=lambda p: (p[0] >> begin) & mask))
    return result

keys = [22,4,20,6,31,15,7,15,2]
ids = list('ABCDEFGHI')
offsets = [0,4,9]
full = sort_fixture(keys,ids,offsets,0,32)
limited = sort_fixture(keys,ids,offsets,0,4)
def fmt(rows):
    return ' '.join(f'{k}:{v}' for k,v in rows)
print('full   ', fmt(full))
print('low4   ', fmt(limited))
print('bad_offsets', sort_fixture(keys,ids,[0,5,4,9],0,32))
assert full == [(4,'B'),(6,'D'),(20,'C'),(22,'A'),
                (2,'I'),(7,'G'),(15,'F'),(15,'H'),(31,'E')]
assert limited == [(4,'B'),(20,'C'),(22,'A'),(6,'D'),
                   (2,'I'),(7,'G'),(31,'E'),(15,'F'),(15,'H')]
assert sort_fixture(keys,ids,[0,5,4,9],0,32) is None
```

```console
$ python segment_gate.py
full    4:B 6:D 20:C 22:A 2:I 7:G 15:F 15:H 31:E
low4    4:B 20:C 22:A 6:D 2:I 7:G 31:E 15:F 15:H
bad_offsets None
```

The ordering of A and D in the first segment reveals why testing a truncated comparator against only a low-range dataset is inadequate. The low-four-bit order is a valid ordering under that comparator but is incorrect if the requirement is full unsigned numerical order. The second segment deliberately contains tied keys and key 31, which also shares low bits with 15. Use both a matched-domain case and an out-of-domain negative admission case. Never submit the deliberately invalid offset vector to a GPU kernel.

## Run a native positive-control comparison

On a disposable GPU allocation with supported hardware, pinned ROCm 6.4.3 and its rocPRIM headers, run an explicitly tiny nine-record test. Capture software revisions, GPU identity and the compiler architecture. The target code below is a proposed native procedure implementing the documented API. It has not been compiled or executed in the local CPU environment. Use distinct input and output allocations, a separately owned stream and private temporary storage. Compare full payload IDs, not just keys. The full-width path is the production-candidate control; the low-four-bit trial is a valid, separately specified comparator test on the same data, not an admitted shortcut for full sorting.

```cpp
#include <hip/hip_runtime.h>
#include <rocprim/rocprim.hpp>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <vector>

static void ck(hipError_t e) {
    if(e!=hipSuccess) {
        std::cerr<<hipGetErrorString(e)<<"\n";
        std::exit(2);
    }
}
template<class T> T* alloc(size_t n) {
    T* d=nullptr;
    ck(hipMalloc(&d,n*sizeof(T)));
    return d;
}
int main() {
    using U=uint32_t;
    static_assert(sizeof(U)==4);
    std::vector<U> key={22,4,20,6,31,15,7,15,2};
    std::vector<U> id={0,1,2,3,4,5,6,7,8};
    std::vector<U> off={0,4,9};
    const std::vector<U> full={1,3,2,0,8,6,5,7,4};
    const std::vector<U> low4={1,2,0,3,8,6,4,5,7};
    U* inK=alloc<U>(9), *outK=alloc<U>(9);
    U* inV=alloc<U>(9), *outV=alloc<U>(9), *dOff=alloc<U>(3);
    ck(hipMemcpy(inK,key.data(),36,hipMemcpyHostToDevice));
    ck(hipMemcpy(inV,id.data(),36,hipMemcpyHostToDevice));
    ck(hipMemcpy(dOff,off.data(),12,hipMemcpyHostToDevice));
    hipStream_t s;
    ck(hipStreamCreateWithFlags(&s,hipStreamNonBlocking));
    bool good=true;
    for(unsigned bits : {32u,4u}) {
        size_t bytes=0;
        void* temp=nullptr;
        ck(rocprim::segmented_radix_sort_pairs(
            temp,bytes,inK,outK,inV,outV,9,2,dOff,dOff+1,0,bits,s));
        ck(hipMalloc(&temp,bytes ? bytes : 1));
        ck(rocprim::segmented_radix_sort_pairs(
            temp,bytes,inK,outK,inV,outV,9,2,dOff,dOff+1,0,bits,s));
        ck(hipStreamSynchronize(s));
        std::vector<U> gotK(9),gotV(9),unchangedK(9),unchangedV(9);
        ck(hipMemcpy(gotK.data(),outK,36,hipMemcpyDeviceToHost));
        ck(hipMemcpy(gotV.data(),outV,36,hipMemcpyDeviceToHost));
        ck(hipMemcpy(unchangedK.data(),inK,36,hipMemcpyDeviceToHost));
        ck(hipMemcpy(unchangedV.data(),inV,36,hipMemcpyDeviceToHost));
        const auto& want=bits==32 ? full : low4;
        bool ok=gotV==want && unchangedK==key && unchangedV==id;
        for(size_t j=0;j<want.size();++j) ok &= gotK[j]==key[want[j]];
        std::cout<<"end_bit="<<bits<<" workspace="<<bytes
                 <<" matches="<<ok<<"\n";
        good &= ok;
        ck(hipFree(temp));
    }
    ck(hipStreamDestroy(s));
    ck(hipFree(dOff)); ck(hipFree(outV)); ck(hipFree(inV));
    ck(hipFree(outK)); ck(hipFree(inK));
    return good ? 0 : 1;
}
```

Save as `segment_sort.cpp` and build using the allocated device's approved architecture/compiler configuration:

```bash
hipcc --version
rocminfo
hipcc -O2 segment_sort.cpp -o segment_sort
./segment_sort
```

A successful process verifies the observed tiny permutations and intact input arrays. The workspace value and status should come from actual execution, not from the Python fixture. This code uses an independent temporary allocation for each invocation and does not share it with another stream. Error exits terminate only the scratch process; a persistent service should retire checked resources rather than exiting the whole service. A rejected allocation or native disagreement blocks the proposed sort path until investigated.

## Extend to realistic partitions and decide on rollout

Repeat using application-generated regional offsets, skewed region sizes, duplicate keys at multiple frequencies, max-width unsigned keys and distinct payload IDs greater than the per-region length. Qualify empty/singleton regions, all-equal keys and boundary lengths the application actually emits. If the default policy includes all 32 bits, deliberate high-bit variations should still sort correctly. If a shortened integer range is proposed, first verify that the run's actual keys satisfy its declared bound. Hold rather than silently masking high bits.

Measure submitted and accepted records, not raw kernel invocation count. Report the size distribution (including the largest regions and empty segments), key width, payload width, selected bit interval, temporary size, number of simultaneous streams and complete data-transfer plus GPU and postprocessing time. The output may be correct for a uniformly distributed tiny test and behave differently under skew in a production scientific graph. Distinguish measured target data from synthetic or proposed tests. Keep an independently qualified full-width sort or CPU reference path for controlled rollback, and invalidate any cached workspace configuration when its documented eligibility changes.

See [GPU rank affinity contracts](/writing/gpu-rank-affinity-contract/) for a related identity problem across physical scheduling and [reproducibility is not GPU correctness](/writing/reproducibility-is-not-gpu-correctness/) for why order determinism alone does not establish valid results.
