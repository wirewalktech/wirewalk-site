---
layout: "post"
title: "HIP occupancy advice: separate launch coverage from resource tuning"
seo_title: "HIP occupancy: grid coverage and launch-size qualification"
description: "Qualify ROCm HIP occupancy recommendations with full logical domain coverage, dynamic shared-memory settings and device-specific acceptance before benchmarking."
summary: "Occupancy APIs yield resource-informed launch suggestions; independent coverage tests protect scientific correctness across launch policies."
date: "2027-01-02T05:38:44-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/hip-occupancy-grid-coverage-qualification/"
tags: ["ROCm", "HIP", "GPU Kernels", "Launch Geometry"]
content_type: "Technical guide"
domain: "Accelerator kernel launch qualification"
reference_topics: ["accelerators", "benchmarking", "parallel-programming", "software-environments"]
---

A portable GPU solver may ask the HIP runtime for resource-informed launch parameters instead of using one fixed configuration. This can be useful when compiler flags, device generation and shared-memory use differ across nodes. The returned minimum grid size for potential occupancy is not, however, the number of blocks required to visit every element of a scientific domain. A launch that looks well-sized for occupancy can quietly omit rows of an input when the kernel uses a one-element-per-thread mapping. That defect is especially easy to miss when a small commissioning test happens to fit inside the suggested grid.

The version boundary for this guide is ROCm HIP 6.4.3's [occupancy API](https://rocm.docs.amd.com/projects/HIP/en/docs-6.4.3/reference/hip_runtime_api/modules/occupancy.html) and [HIP C++ language extensions](https://rocm.docs.amd.com/projects/HIP/en/docs-6.4.3/how-to/hip_cpp_language_extensions.html). The occupancy API describes `hipOccupancyMaxPotentialBlockSize` as a query for a suggested grid and block size for maximum potential occupancy, with the returned grid described as the minimum grid size for that purpose. It also documents `hipOccupancyMaxActiveBlocksPerMultiprocessor` for a specified block size and dynamic shared-memory bytes. These interfaces do not execute the application kernel or prove its result. The local fixture executes a scalar coverage model; it has no HIP runtime or device measurement.

## Document the launch geometry and work mapping independently

The work-item domain is part of the scientific or serving problem. For a one-dimensional array of N elements, a direct mapping from global thread index to element index requires at least N logical threads, but threads beyond the final partial block must not read or write the array. A striding kernel with the same domain accepts another policy: each logical thread handles the subsequence starting at its index and increasing by the total valid launch thread count. If N is nonzero and the stride is positive, every valid element has one residue and exactly one corresponding thread in that policy. Both mappings use the block size on the device, but their grid requirements differ.

Use ceiling division without unchecked addition overflow, for instance N / B plus an increment when N modulo B is nonzero. Check N and B against the data representation, launch dimensions, kernel's own indexing width, device and kernel constraints. In this HIP version the occupancy API documentation also cautions against a dimension where gridDim times blockDim is at least 2^32. A production kernel with broader logical input can use checked tiling or another supported mapping; do not launch an oversized grid because the problem size happens to fit a host-side integer.

Grid-striding is not a blanket valid transformation. A block containing a collective reduction, barrier or cooperative tile may rely on all threads reaching the same phase. Converting a direct one-element kernel into a per-thread loop can introduce divergent barrier participation, change the accumulation order, add state dependencies or change the relationship between input and output tiles. Test the transformation only for an explicitly safe mapping. For a multi-axis stencil record halos, tile ownership and boundary conditions; the simple one-dimensional fixture does not model stencil dependencies.

| Field | Record |
|---|---|
| Logical domain | Element count, shape, region bounds, output ownership and numerical invariants |
| Target | Device and architecture, runtime/compiler versions, compiled kernel and options |
| Launch | Requested and actual block/grid dimensions, dynamic shared-memory bytes |
| Resource advice | Occupancy query API, returned status and recommendation, query arguments |
| Admission | Coverage, output comparison, valid workload completion, throughput and resource data |

## Execute a coverage counterexample

Save the following as `hip_grid.py`. The input length is 1,003 and the fictional minimum grid and block sizes are four and sixty-four. Neither value came from a HIP API call. An undersized direct launch covers only 256 elements. The complete direct layout uses ceiling division, includes a partial tail and visits each valid element exactly once. A smaller grid with a positive striding policy also covers the entire domain.

```python
from collections import Counter

# Hypothetical occupancy recommendation; not a GPU query.
n, block, min_grid = 1003, 64, 4
def coverage(grid, stride):
    seen = Counter()
    for tid in range(grid*block):
        if stride:
            for i in range(tid, n, grid*block):
                seen[i] += 1
        elif tid < n:
            seen[tid] += 1
    return seen

unfinished = coverage(min_grid, False)
full_grid = (n + block - 1)//block
for label, grid, stride, expected in [
    ("suggested one-pass", min_grid, False, 256),
    ("full one-pass", full_grid, False, n),
    ("suggested strided", min_grid, True, n),
]:
    seen = coverage(grid, stride)
    assert len(seen) == expected
    assert all(v == 1 for v in seen.values())
    print(label, "grid", grid, "visited", len(seen), "missing", n-len(seen))
assert set(unfinished) != set(range(n))
```

```console
$ python hip_grid.py
suggested one-pass grid 4 visited 256 missing 747
full one-pass grid 16 visited 1003 missing 0
suggested strided grid 4 visited 1003 missing 0
```

The fixture intentionally measures neither time nor occupancy. Even on a device whose native query happened to return these exact numbers, the output is only an index-coverage calculation. The fact that the strided fixture passes does not imply a smaller grid is faster: fewer blocks can change parallelism, resource use and memory-access behavior and a striding policy can make work per thread uneven. The native experiment must judge useful results.

For additional tests use sizes smaller than a single block, exactly divisible sizes and sizes one element past a block boundary. The host coverage audit should reject nonpositive or overflowed launch dimensions before launch; for a zero-volume problem define a no-work path rather than launching an invalid grid. Test at least one irregular real input shape, not just multiples of the selected block size. Record a sample of explicit expected output indices to detect accidentally skipped or repeated work.

## Qualify the target kernel in an isolated development allocation

Reserve an approved accelerator or test node and inventory its device properties with the installed toolchain; record HIP runtime and compiler versions and build target of the actual kernel binary. Check that the kernel launches through the intended ROCm platform and is compiled for the admitted architecture. Do not use site-wide scheduling changes, privileged controls or production workloads to conduct this exercise.

Build a bounded native control kernel that performs a simple deterministic transform into an independent output array, with each element's expected value dependent on its unique index. Initialize the output to a sentinel that differs from every correct value. Allocate only bounded local buffers and precompute a reference on the host. Implement the one-pass mapping with a bounds check; create the strided variant with a checked positive stride and a bounded loop. These variants should have no barriers or cross-thread communication. Use an appropriately wide integer for the logical offset and check conversions from launch dimensions. Keep the input, output size and arithmetic type identical across both variants.

Use the occupancy API with the actual device function pointer, not a similar toy kernel if tuning the production kernel later. For the constant dynamic-shared-memory case record the exact number of bytes requested at launch. `hipOccupancyMaxPotentialBlockSize` takes a block size limit argument alongside that shared-memory amount. Check the return code and inspect both returned grid and block sizes; a valid result is a suggestion rather than an application-specific launch contract. Where shared-memory use is a function of block size, the cited API documents variable-shared-memory occupancy variants with a unary mapping. Use the release-specific callable form only when the real kernel's resource requirement has that relationship. Never query as if shared-memory usage were zero and then launch at a much larger value without requalification.

At each legal candidate block size call `hipOccupancyMaxActiveBlocksPerMultiprocessor` with the same function and dynamic shared-memory bytes intended for that launch. Save the returned number of blocks as resource advice. It is not a measured count of active compute units or wavefronts over time. The output may identify an invalid or less promising candidate; check device/kernel constraints and exit early when a query fails. The kernel may have compile-time bounds or resource-use constraints not represented by a host-side work-coverage formula.

Use the full logical grid for the one-pass mapping, or a correctly strided grid chosen from a positive legal recommendation for the strided mapping. Use the appropriate launch syntax and check immediate and asynchronous status, synchronizing the test stream before reading back results. Check every sentinel for overwrite and the resulting numerical value against the host reference. Include tail-only failures among test diagnostics. If any mismatch appears, stop profiling and inspect indexing, shape and ownership before treating occupancy as a performance issue. Do not intentionally launch an illegal configuration on a shared accelerator just to observe its error.

For the actual production kernel conduct a separate phase with real types, resource attributes, launch bounds, numerical tolerance, tile halo or reductions and the application acceptance check. A kernel with dynamic shared memory, vectorized representation or barriers needs its own correctness evidence. Do not assume the fixture establishes support for such transformations. No native HIP command or GPU profiler was executed for this guide.

## Interpret occupancy in the capacity decision

A higher potential occupancy can help hide latencies, but a bandwidth-bound or compute-bound kernel may reach a useful limit with fewer resident waves. Compare actual elapsed time and accepted work with the same input. Include costs of launch, transfer and intermediate reduction if they are on the end-to-end path. Freeze compiler settings, resource bytes and work mapping when comparing block-size variants unless the purpose is specifically to qualify a different binary. If the smaller-block variant improves occupancy advice but increases instruction count or shared-memory overhead, the acceptance decision belongs to measured useful work, not the query output.

Record the throughput distribution and total processed elements for matched workloads; compare bitwise exact outputs for the integer control and a documented, scale-appropriate tolerance for the real solver. Add resource and time profiles only with target-specific instrumentation and avoid claiming a predicted occupancy equals an observed occupancy counter. A regression concentrated on odd-sized or small batches often suggests coverage or launch overhead rather than an arithmetic-throughput problem. A regression concentrated at particular shared-memory sizes suggests the resource arguments should be reviewed before retuning.

Preserve a previously validated fixed geometry and binary as rollback. Remove a candidate configuration from admission if any correctness or resource check fails; drain outstanding work before switching policies and release the test buffers. Promote an occupancy-informed launch table only for exact architecture, kernel, resource and workload cohorts it passed. Requalify on source, compiler, runtime and relevant hardware changes. See [ROCm GPU debugger and profiler workflow](/writing/amd-rocm-rocgdb-rocprofv3-gpu-analysis/) and [CUDA cooperative grid residency](/writing/cuda-cooperative-grid-residency-admission/) for distinct diagnostics and cross-platform admission concepts; neither article establishes a HIP occupancy benchmark.

Related engineering method: [CUDA dynamic shared memory: qualify opt-in before admitting a tile](/writing/cuda-dynamic-shared-memory-optin-qualification/).
