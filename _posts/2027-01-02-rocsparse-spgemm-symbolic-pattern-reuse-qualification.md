---
layout: "post"
title: "rocSPARSE SpGEMM: qualify symbolic pattern reuse before numeric updates"
seo_title: "rocSPARSE SpGEMM: validate symbolic pattern reuse and output capacity"
description: "Gate staged sparse matrix multiplication on exact CSR pattern identity, checked output allocation, completed numeric work and independent residual checks."
summary: "A local sparse-pattern fixture demonstrates why unchanged output nonzero counts do not qualify symbolic reuse across accelerator updates."
date: "2027-01-02T07:33:42-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/rocsparse-spgemm-symbolic-pattern-reuse-qualification/"
tags: ["ROCm", "rocSPARSE", "SpGEMM", "Sparse matrices", "Validation"]
content_type: "Technical guide"
domain: "Accelerated sparse matrix multiplication and symbolic reuse"
reference_topics: ["accelerators", "benchmarking", "parallel-programming", "reliability", "applications"]
---

Sparse matrix products often recur in adaptive simulation and graph-driven scientific workloads. A sequence of matrices may change values while retaining the same structural nonzeros. Separating symbolic work (discovering output positions) from numeric work (computing values at those positions) can save repeated pattern discovery. But the cache key for symbolic work is not just the number of input and output entries. If an updated matrix has the same dimensions, row counts and total number of nonzeros but a different set of columns, a cached output pattern may no longer represent the product. A memory allocator can still find enough space for the stale pattern, making this especially dangerous as a silent numerical failure.

The [rocSPARSE 3.4.0 generic functions reference for ROCm 6.4.3](https://rocm.docs.amd.com/projects/rocSPARSE/en/docs-6.4.3/reference/generic.html#rocsparse-spgemm) defines staged sparse matrix multiplication using `rocsparse_spgemm`. Its operation includes a scaled product and optionally an additive sparse matrix D. The simple qualification below fixes alpha to 1 and beta to 0 and uses non-transposed, zero-based CSR matrices with finite single-precision values. The same reference explicitly distinguishes a full compute stage from the symbolic-plus-numeric sequence for repeated value updates; those two reuse stages support CSR in this release. It also states that the routine may not produce deterministic results, executes asynchronously relative to the host, and does not support a HIP graph context. Do not extrapolate those semantics to a different API or version without reading its reference.

## Establish the generation identity

In CSR, an integer row-offset array has one entry more than the number of rows, and each row owns a half-open interval of column and value entries. The [rocSPARSE auxiliary reference](https://rocm.docs.amd.com/projects/rocSPARSE/en/docs-6.4.3/reference/auxiliary.html) documents the CSR descriptor constructor and pointer-binding APIs. For this gate, use sorted unique column indices per row and an explicit index base; check the row offsets start at zero, are nondecreasing, terminate at the stored-entry count, and index an in-bounds column for every entry. These are our conservative admission requirements for the tested input, not an assertion that every format variant obeys the same constraints.

A cache generation should bind the exact ordered row offsets and column indices, dimensions, type and base for A and B, plus D if used. Also bind the operation settings, arithmetic and index types, relevant scalar policy, selected algorithm, descriptor/allocation identities, library and device context, and the resulting output-pattern identity. A structural hash may accelerate equality checks if its collision handling is defined, but a host-side manifest for this small test can just compare full arrays. Equal hashes without provenance, or a stale hash tied to arrays mutated asynchronously, is insufficient. Do not allow numeric-only execution while a producer can change structural arrays.

Structural entries may have a numerically zero result due to cancellation. Pruning explicitly stored zeros or changing an ordering changes the storage generation; it is not just another numeric update. Budget using the entries required by the actual symbolic representation and checked integer arithmetic. The pinned reference warns that when a product requires wider index representation than its inputs, the user must choose appropriate input index precision in advance; one cannot rely on a small input index type to represent a bigger output. It also notes extra temporary allocation in some very long output rows (more than 4096 entries per row). Record both staged workspace and observed peak allocation, rather than treating the queried work buffer as total memory.

```text
Structure A, B + scalar policy + context
            |
            v
query workspace -> NNZ and C row offsets -> allocate C -> symbolic columns
                                                           |
     identical structure, new values --------------------> numeric
     changed columns / policy / context ----> retire and rebuild all stages
                                                           |
                                          wait -> validate -> publish result
```

## Test a structural change without a capacity change

The CPU-only Python 3.12 fixture below derives exact small CSR patterns and products using integer arithmetic. It intentionally uses identity B for a transparent test: the identity preserves the difference in A's column ownership. This fixture models the cache admission policy and does not simulate rocSPARSE internals, work-buffer use, or performance. Save as `spgemm_pattern_gate.py`.

```python
def csr(matrix):
    row, col, val = [0], [], []
    for r in matrix:
        for j, v in enumerate(r):
            if v:
                col.append(j)
                val.append(v)
        row.append(len(col))
    return tuple(row), tuple(col), tuple(val)

def pattern(a,b):
    return csr(a)[:2],csr(b)[:2]

def product(a,b):
    return [[sum(x*y for x,y in zip(row,col))
             for col in zip(*b)] for row in a]

a = [[1,2,0],[0,0,3]]
b = [[1,0,0],[0,1,0],[0,0,1]]
a2 = [[2,4,0],[0,0,6]]
a3 = [[1,0,2],[0,3,0]]
key = pattern(a,b)
for name,x in [('initial',a),('values_only',a2),('moved_column',a3)]:
    c = csr(product(x,b))
    reuse = pattern(x,b) == key
    print(f'{name}: row={list(c[0])} col={list(c[1])}'
          f' values={list(c[2])} reuse={reuse}')
    assert reuse == (name != 'moved_column')
assert csr(product(a,b))[0] == csr(product(a3,b))[0]
assert csr(product(a,b))[1] != csr(product(a3,b))[1]
print('equal_row_offsets_and_nnz_do_not_prove_pattern_identity')
```

```console
$ python spgemm_pattern_gate.py
initial: row=[0, 2, 3] col=[0, 1, 2] values=[1, 2, 3] reuse=True
values_only: row=[0, 2, 3] col=[0, 1, 2] values=[2, 4, 6] reuse=True
moved_column: row=[0, 2, 3] col=[0, 2, 1] values=[1, 2, 3] reuse=False
equal_row_offsets_and_nnz_do_not_prove_pattern_identity
```

The moved-column case retains the same output row offsets and number of entries, but its stored column identity differs. Substituting only the new values into a stale output skeleton would give the wrong matrix. Changing A's values without changing its pattern preserves eligibility under the deliberately narrow policy. A production implementation must also bind the B pattern, scalars, operation configuration and all descriptor ownership fields; the test's fixed settings and integer values are not a general hash or resource manager.

## Execute staged qualification on a development GPU

Use a bounded, isolated allocation with a supported AMD accelerator and installed ROCm 6.4.3 rocSPARSE/HIP development libraries. Capture actual package/build versions, device identity, driver/runtime compatibility and code digest. The native check below is a proposed API sequence for the fixture, not executed or compiled locally. Build all arrays from the fixture's rows; for each candidate, compare a copied output against the independently computed dense reference. Do not deliberately invoke the numeric stage with stale structure — reject such cases in host validation before any GPU operation.

Use the documented `rocsparse_spgemm` signature with both operation enums `rocsparse_operation_none`. Set host pointer mode explicitly, alpha=1 and beta=0. For D under this beta-zero contract, the documented example creates an empty CSR descriptor. Use distinct C storage even if an API might allow an alias in other circumstances. The constructor is `rocsparse_create_csr_descr`; for this small case it takes rows, columns, number of stored entries, row/column/value pointers, both index types, base and value datatype. Use `rocsparse_indextype_i32`, `rocsparse_index_base_zero` and `rocsparse_datatype_f32_r`.

| Matrix | Dimensions | Row offsets | Columns | Values |
|---|---:|---|---|---|
| A | 2 × 3 | 0, 2, 3 | 0, 1, 2 | 1, 2, 3 |
| B | 3 × 3 | 0, 1, 2, 3 | 0, 1, 2 | 1, 1, 1 |
| D | Empty descriptor as in pinned example | — | — | — |
| C before staged NNZ | 2 × 3 | Device allocation for 3 offsets | Null | Null |

A small harness establishes a handle, its own HIP stream, checked input copies and these descriptors. Implement wrappers that check every `rocsparse_status` or `hipError_t` and stop/retire an isolated test on the first failure. The following is the **target stage fragment**, to be embedded in that harness after descriptor creation, not a standalone executable. The `sync` boundaries are deliberately conservative: use actual completion before reading outputs or changing source values. `C` initially has zero declared entries and a valid row-offset allocation.

```cpp
// A, B, D, C are initialized rocSPARSE descriptors.
// h is the context with an explicitly associated test stream s.
// ck() checks both API families and halts on error.
float alpha=1.0f, beta=0.0f;
ck(rocsparse_set_pointer_mode(h,rocsparse_pointer_mode_host));
size_t bytes=0;
void* work=nullptr;
auto stage=[&](rocsparse_spgemm_stage phase) {
    ck(rocsparse_spgemm(h,rocsparse_operation_none,
       rocsparse_operation_none,&alpha,A,B,&beta,D,C,
       rocsparse_datatype_f32_r,rocsparse_spgemm_alg_default,
       phase,&bytes,work));
};
stage(rocsparse_spgemm_stage_buffer_size);
ck(hipStreamSynchronize(s));
// Use a non-null pointer for execution, including if bytes is zero.
ck(hipMalloc(&work,bytes ? bytes : 1));
stage(rocsparse_spgemm_stage_nnz);
ck(hipStreamSynchronize(s));
int64_t rows=0,cols=0,nnz=0;
ck(rocsparse_spmat_get_size(C,&rows,&cols,&nnz));
if(rows!=2 || cols!=3 || nnz!=3) std::exit(1);
// rowC was allocated for 3 offsets before creating C.
int* colC=nullptr;
float* valC=nullptr;
ck(hipMalloc(&colC,nnz*sizeof(int)));
ck(hipMalloc(&valC,nnz*sizeof(float)));
ck(rocsparse_csr_set_pointers(C,rowC,colC,valC));
stage(rocsparse_spgemm_stage_symbolic);
ck(hipStreamSynchronize(s));
stage(rocsparse_spgemm_stage_numeric);
ck(hipStreamSynchronize(s));
// Copy the 3 row offsets, 3 column indices and 3 values.
// Validate at host against A*B from the independent fixture.
// For same-pattern A2, replace only values while stream is idle.
```

The workspace query uses a null pointer only in the initial stage; after allocation, keep the buffer resident through completion. The C pointer-binding call is not just a pointer swap: the logical dimensions and previously discovered count must match the allocations. A safe harness checks the host-retrieved row offsets for monotonicity and expected terminal count before constructing comparisons. Use the symbolically produced column identities, not the assumed insertion order of a different sparse library.

Run an independent complete baseline with fresh descriptors using the documented query, NNZ and `rocsparse_spgemm_stage_compute` stages. On the repeated numeric path, after checking first results, replace A values with 2, 4, 6 in the same ordered slots, leaving the pattern unchanged. Re-run only the numeric stage and independently validate every row/column and corresponding computed value. Copy both C structural arrays as well as values after the update. Expected exact mathematical results are the fixture outputs; permit an application-declared floating-point tolerance on general non-integer workloads. Nonfinite results and misplaced columns are failures, even where a loose residual would hide them.

Test a third case with the changed column pattern, but **build a new generation** rather than sending this structurally incompatible change to an existing numeric-only path. Use the same selected scalar contract; compare against the third CPU reference. At the end of each native trial synchronize, destroy descriptors and handle, free owned allocations (including work), then destroy any owned stream. For persistent services, retain objects until all dependent work is complete.

On the target environment a complete harness embedding this stage fragment can be built and inspected using:

```bash
hipcc --version
rocminfo
hipcc -O2 spgemm_pattern.cpp -lrocsparse -o spgemm_pattern
./spgemm_pattern
```

Here `spgemm_pattern.cpp` is the completed local harness, not an included downloadable binary or a claim of successful GPU execution. Stop if headers, library versions, selected operation or allocated device do not match the intended test. No command in this sequence needs to probe another process or alter a shared device configuration.

## Make reuse an explicit procurement and runtime gate

Benchmark pattern build and numeric update separately. Include input value transfer, output retrieval and verification in an independently reported accepted-update metric. Compare the same matrices across full recomputation and numeric-only paths, measuring wall time and peak memory after a correct reference pass. Record the distribution of long-row fill, dimensions, sparsity, index width and observed number of structural changes. In a simulation with frequently changing topology, the one-time symbolic expense may be repeatedly incurred and the headline numeric-only throughput may be irrelevant.

The rollback is a tested fresh-descriptor full-compute path. Invalidate the cached generation when structure, type, operation, ownership or software context changes, or when any numeric/reference check fails. Rebuilding safely may be slower than reuse; silently publishing a stale sparse product is worse. Track rejected reuse attempts and actual accepted updates separately. No local fixture timing establishes acceleration or target platform memory consumption.

Related implementation contracts: [cuSPARSE SpMV preprocessing buffer qualification](/writing/cusparse-spmv-preprocess-buffer-qualification/) covers a different sparse operation and its preprocessing lifetime, and [GPU correctness versus reproducibility](/writing/reproducibility-is-not-gpu-correctness/) explains why exact replay alone is not proof of mathematical validity.
