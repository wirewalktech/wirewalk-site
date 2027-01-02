---
layout: resource
title: "Scientific partition ownership and halo audit"
seo_title: "Scientific Array Partition Ownership and Read Halo Audit"
description: "Check one-dimensional scientific shard write coverage, duplicate ownership and clipped read halos with a bounded, offline Python acceptance tool."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable scientific correctness tool
permalink: /guides/partition-ownership-audit/
---

A distributed scientific pipeline can process every assigned shard without reporting an error and still produce an incorrect global array. Adjacent processes might both write the same element, leave a gap, or omit a neighbor needed by a local stencil. A performance comparison using those results is invalid. This offline audit asks a deliberately narrow question: **does a declared one-dimensional partition own each output element exactly once, and does each shard declare a contiguous input interval covering its complete finite read neighborhood?** It separates write ownership from read access; duplication of the latter is expected.

Download the [Python partition audit](/assets/lab-tools/partition-ownership-audit.py), [synthetic manifest](/assets/lab-tools/partition-ownership-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). The program requires Python 3 and only its standard library. It reads one bounded local JSON manifest and emits a report without reading the scientific data, assigning ranks, opening distributed files or running a cluster workload.

## Freeze the mathematical and storage boundary

Define the operation over one global axis with length N and integer zero-based coordinates in the half-open interval [0,N). A shard's write interval [a,b) includes a but excludes b. Its required read neighborhood extends left by L elements and right by R elements, clipped to the physical domain. For a fixed finite stencil the expected in-domain input interval is [max(0,a-L), min(N,b+R)). The caller, not the tool, must choose L and R for the complete composed operation. Two successive finite stencils can require a larger halo than either stage alone; a nonlinear, iterative, or data-dependent solver may not have a static halo at all.

The [Dask array map_overlap reference](https://docs.dask.org/en/stable/generated/dask.array.map_overlap.html) describes sharing neighboring zones, applying a function and trimming the overlap, including rechunking if the overlap exceeds chunk size. The [Open MPI 5.0.7 MPI_Type_create_subarray reference](https://docs.open-mpi.org/en/v5.0.7/man-openmpi/man3/MPI_Type_create_subarray.3.html) describes a datatype for a subarray confined within a larger array, including C and Fortran storage orders. Those interfaces illustrate why the computed array's ownership and read support must be recorded separately. This tool does not evaluate either library's behavior. Pin the actual package version, layout order, axis and index conversion before executing a target test.

Use this audit only when all writes form contiguous intervals on the same global axis and all required reads are contiguous intervals clipped at physical edges. It has no model of periodic wraparound, reflected element identity, padding values, sparse masks, unstructured mesh adjacency, strided/interleaved ownership, two-dimensional corners, GPU addressing or byte layout. For multidimensional slabs, the other axes must be complete and identical; auditing independent projections does not prove that a multidimensional tiling covers the Cartesian product. Distinguish array elements from bytes and records. If a transform changes resolution, define its input/output coordinate mapping separately before using any audit.

## Manifest contract and decision

| Field | Definition |
| --- | --- |
| revision | Sanitized identifier for this exact domain, operation and shard manifest |
| length | Positive global element count, at most 2^63−1 |
| left_radius, right_radius | Nonnegative integer dependency distances, each at most length |
| shards | 1–2048 unique records, each with a short sanitized id |
| write | Nonempty half-open output interval within [0,length) |
| read | Nonempty half-open declared accessible input interval within the same global coordinates |

The manifest is limited to 262,144 bytes. Unknown fields, duplicate keys or identifiers, out-of-bounds intervals, booleans in numeric fields, empty intervals and malformed inputs fail closed. The tool sorts at most two ownership boundary events per shard and sweeps between adjacent coordinates, accumulating writer multiplicity. It does not allocate an array of length N. A segment with zero writers is a gap; one with two or more is multiply owned. The total multiply-owned element count measures the length of the affected union, not the number of extra writes. Read containment is evaluated for every shard independently. The reported summed read length includes duplicates; it is logical declared read work, not network bytes, allocation size, memory bandwidth or a storage amplification measurement. Time complexity is O(S log S) and event storage O(S) for S shards; this is an algorithmic property, not a timing benchmark.

Exit 0 means eligible for review of the declared contract, not measured correctness. Exit 1 means the manifest must be held for a gap, overlap or insufficient read interval. Exit 2 means invalid input. A declared interval is not evidence that its values are actually read or written correctly.

## An intentional seam failure

The supplied fixture has twelve output positions, left radius two, right radius one. These ownership intervals are intentionally wrong:

```text
Global index: 00 01 02 03 04 05 06 07 08 09 10 11
Write a:       A  A  A  A
Write b:                B  B  B  B  B
Write c:                                  C  C  C
Writer count:  1  1  1  2  1  1  1  1  0  1  1  1
Overlap [3,4); gap [8,9).
```

Shard b claims [3,8) but reads [2,9), instead of the required [1,9). The other two read intervals contain their clipped required neighborhoods. The following values are actual fields from the local synthetic fixture run on January 2, 2027; no hardware or application benchmark was performed.

```console
$ python3 partition-ownership-audit.py partition-ownership-fixture.json
```

| Report field | Observed result |
| --- | --- |
| status | hold |
| unowned_elements | 1 |
| multiply_owned_elements | 1 |
| invalid_ownership_spans | [3,4) two writers; [8,9) zero writers |
| shards_missing_required_read | 1 |
| declared_read_elements_including_duplicates | 17 |
| Exit code | 1 |

For the corrected manifest, change b's write interval to [4,8) and c's write interval to [8,12); change c's read interval to [6,12). b's existing read [2,9) then covers its required halo. The unit suite verifies this corrected file is eligible for review. Six local tests also check an index domain near 2^63−1, strict input rejection, CLI status and 1,000 seeded random cases against a separate pointwise ownership and dependency oracle. Nothing was inferred about a production data set.

## Qualification procedure

1. On a small immutable input with a known analytic or serial solution, derive the exact global indexing scheme, boundary behavior, stencil order, data type and required accuracy. Include nonuniform values and impulse signals just inside and outside each intended seam. Freeze a sanitized manifest of the exact rank-to-shard plan, including idle ranks separately if relevant.
2. Review the manifest independently of the application configuration and run the audit. For a hold, inspect the global range and per-shard required read. Correct the plan or choose a supported decomposition; do not clamp or delete scientific results to make a report pass. Re-run against the same extent and mathematical operation.
3. Run the reference and sharded calculations in an isolated qualification allocation. Test different shard counts, uneven sizes, tiny edge shards, physical boundary conditions and a reordering of rank IDs. Compare full-array differences, edge and seam-specific residuals, expected invariants and dtype-specific tolerances. Verify exact shape and output coordinates and use checksums for immutable inputs or deterministic byte-exact outputs where meaningful. Never apply a checksum requirement to nondeterministic floating-point output without an appropriate numerical acceptance definition.
4. If results pass, measure useful accepted results per wall-clock allocation, peak memory at each rank, communication and actual storage bytes at consistent boundaries; compare to the serial or previously qualified decomposition. A successful mathematical range audit does not establish that these measurements meet a procurement target.
5. For an invalid or failed result, hold the candidate plan. Restore the earlier supported partition configuration and known-good outputs, isolate invalid generated results from downstream workflows and retain the failed synthetic artifacts. This offline script makes no system changes and has no rollback requirement of its own. Never overwrite a production checkpoint or shared scientific dataset while testing.

Use the complementary [SciPy Gaussian slab halo qualification](/writing/scipy-gaussian-filter-halo-slab-qualification/) for numerical seam comparisons, [MPI-IO file-view offset qualification](/writing/mpi-io-file-view-offset-qualification/) for file byte mapping, and [WRF staggered-wind tile ownership](/writing/wrf-staggered-wind-tile-ownership-qualification/) for a staggered-grid example. The [HPC application collection](/applications/) brings workload-specific guides together; the [engineering field library](/guides/engineering-field-library/) provides further acceptance tools.
