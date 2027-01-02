---
layout: post
title: "SciPy COO assembly: distinguish shared coordinates from replayed elements"
seo_title: "SciPy Sparse COO Assembly: Finite Element Duplicate and Retry Validation"
description: Test additive sparse assembly, mesh ownership, retry coverage and physical operator checks before admitting parallel SciPy finite-element workflows.
summary: A native spring-network fixture independently assembles a small stiffness operator, tests COO-to-CSR coalescing, partition sums and rejection of a repeated element.
date: "2027-01-02T00:33:24-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-coo-finite-element-assembly-admission/
tags:
- SciPy
- Finite Elements
- Sparse Matrices
- Mesh Partitioning
- Benchmarking
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Scientific sparse assembly has two very different kinds of duplicates. Distinct mesh elements can legitimately contribute to the same matrix coordinate at a shared degree of freedom. A replayed element caused by an interrupted or repeated worker job is different: its contribution must not enter the operator again. Combining the same coordinates is usually essential to assembling the operator. Combining repeated work as though it were new work silently changes the physics. Faster sparse assembly, higher apparent utilization or a converged linear solver cannot remedy the wrong operator.

The [SciPy 1.17.0 COO array reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.coo_array.html) documents that coordinate entries can repeat and are summed by default when converting to compressed formats. The [CSR array reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.csr_array.html) describes the compressed row representation and operations including duplicate consolidation. The [sparse tutorial](https://docs.scipy.org/doc/scipy-1.17.0/tutorial/sparse.html) distinguishes stored entries from mathematical values and discusses format conversion. The fixture below executes actual SciPy 1.17.0 locally using integers on four synthetic degrees of freedom; it is not an MPI implementation or performance test of a finite-element application.

## Define a generation and contribution identity

Start with a versioned mesh and material manifest. Every element has a stable logical ID and exactly one owner for the current assembly generation, even if several ranks hold copies for boundary calculations. A stable map converts the element's local basis indices to the global degrees of freedom. The map includes orientation, constrained or eliminated indices, field component, and the unit and scaling convention. Each emitted contribution records the generating element identity and expected local term identity before coordinates are reduced. A distributed reducer may subsequently discard this metadata, but only after the intake has reconciled coverage and replay. Matrix row or coordinate alone is not a globally unique contribution ID.

For a simple spring between indices i and j with coefficient k, the 2-by-2 element stiffness contributes k to both diagonal positions and minus k to the off-diagonal positions. Connecting springs at a shared node adds several diagonal contributions to that node. If there are three springs between four nodes in a chain, the middle nodes receive two distinct diagonal terms apiece. The same local basis form is reused each time but the element ID differs. More complex finite elements add many block entries, constrained degrees of freedom and orientation signs. Do not infer their physical correctness from the spring example; the example only illustrates the contribution contract.

Use the declared element set as an input authority. If a retry emits the same element, treat that as a reconciliation event: reject the second occurrence or prove a deterministic single-commit selection for that ID. Conversely, if an expected element does not arrive, do not publish the generation even if the resulting sparse array has the expected dimensions. Reject mismatched generation IDs, unexpected elements, invalid index ranges, wrong basis order and missing local term coverage. Equal element counts do not prove full coverage if one element was dropped and a different one repeated. Capture identities, not just a global cardinality.

## Run a known spring assembly

Save the following as `sparse_assembly.py`. The design deliberately uses small exact integers. It constructs a COO array containing twelve input terms from three elements. The independent dense reference loops over element IDs and writes directly into a four-by-four array. A constant displacement is in the null space of this unconstrained spring chain. For another displacement u, the quadratic form u-transpose K u equals the sum of stiffness times squared displacement differences. These statements are derived from this specific stiffness model. They are not universal checks for operators containing Dirichlet constraints, damping, asymmetric flux or stabilization.

```python
import numpy as np
from scipy import __version__ as scipy_version
from scipy.sparse import coo_array
from collections import Counter

elements = [("e0", 0, 1, 2), ("e1", 1, 2, 3), ("e2", 2, 3, 5)]
u = np.array([0, 2, 3, 7], dtype=np.int64)
def verify(rows):
    actual = Counter(r[0] for r in rows)
    if actual != Counter(r[0] for r in elements):
        raise ValueError("element coverage")
def build(rows):
    data, rr, cc = [], [], []
    for _, i, j, k in rows:
        for r, c, v in ((i,i,k),(j,j,k),(i,j,-k),(j,i,-k)):
            rr.append(r); cc.append(c); data.append(v)
    return coo_array((np.array(data, dtype=np.int64), (rr, cc)),
                     shape=(4,4))
verify(elements)
raw = build(elements)
csr = raw.tocsr()
oracle = np.zeros((4,4), dtype=np.int64)
for _, i, j, k in elements:
    oracle[i,i] += k; oracle[j,j] += k
    oracle[i,j] -= k; oracle[j,i] -= k
expected_energy = sum(k * int(u[j]-u[i])**2
                      for _, i, j, k in elements)
part = build(elements[:2]).tocsr() + build(elements[2:]).tocsr()
retry = elements + [elements[1]]
try:
    verify(retry)
except ValueError as exc:
    print("retry rejected:", exc)
else:
    raise AssertionError("unrejected retry")
print("SciPy", scipy_version)
print("COO stored entries:", raw.nnz, "CSR stored entries:", csr.nnz)
print("CSR diagonal:", csr.diagonal().tolist())
print("constant displacement:", (csr @ np.ones(4, dtype=int)).tolist())
print("energy:", int(u @ (csr @ u)), "element oracle:", expected_energy)
print("partition sum matches:", np.array_equal(part.toarray(), oracle))
print("unfiltered retry energy:", int(u @ (build(retry).tocsr() @ u)))
assert np.array_equal(csr.toarray(), oracle)
assert np.array_equal(part.toarray(), oracle)
assert np.array_equal(csr @ np.ones(4, dtype=int), np.zeros(4))
assert int(u @ (csr @ u)) == expected_energy
assert int(u @ (build(retry).tocsr() @ u)) != expected_energy
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python sparse_assembly.py
retry rejected: element coverage
SciPy 1.17.0
COO stored entries: 12 CSR stored entries: 10
CSR diagonal: [2, 5, 8, 5]
constant displacement: [0, 0, 0, 0]
energy: 91 element oracle: 91
partition sum matches: True
unfiltered retry energy: 94
```

The twelve raw coordinate terms become ten stored CSR entries; the two shared diagonal coordinates are summed as intended. The returned diagonal is 2, 5, 8, 5, consistent with element weights 2, 3 and 5. The independent action-based and element-wise energy evaluations agree at 91. Adding separately assembled partitions reproduces the independent operator. The retry adds a duplicate element with weight 3 spanning displacement values differing by one, and the unchecked operator energy becomes 94. The coverage check rejects this input generation before it enters the accepted reducer.

Both the dense reference and the local assembly loop are deliberately tiny. At full scale, never materialize a dense representation just to qualify a sparse format. Construct a small independent test mesh with known local matrices, then use selected trusted matrix rows, a deterministic set of test vectors, physics-specific invariants and independent residual evaluation. In floating point, assembly order can change roundoff; use tolerances justified by dynamic range, conditioning and required physical accuracy. Do not hide genuine discretization or ownership defects behind a loose tolerance.

## Plan memory and communication for assembly peaks

The COO working representation carries a data value and two coordinate indices per stored term. Under an explicitly verified float64 data and int64 coordinate layout, every term has 24 bytes of array payload. If 25 million elements each emit 16 scalar terms, then 400 million raw terms imply 9.6 billion bytes of that COO payload alone. This arithmetic does not measure SciPy memory: actual index dtype, alignment, allocator overhead, temporary permutations, copies, compression peak and memory fragmentation matter. Determine actual sparse dtypes and `nbytes` from the candidate arrays. A locally compressed contribution can reduce repeated coordinate payload, but any such optimization must retain the correctness proof of coverage before consolidating results.

CSR stores one data value and a column index per stored scalar entry plus a row pointer array, so its size depends on the resulting row structure and actual index widths. CSR can retain explicitly stored numerical zeros; its count of stored entries is not necessarily the count of mathematically nonzero entries. Removing stored zeros is a separate policy choice, especially for symbolic structure reuse or downstream assumptions. Hold that decision constant when comparing formats and solver phases. Check whether a downstream solver expects sorted indices, canonical representation, a particular scalar/index width or a specific square/symmetric matrix structure, and validate that its contract is met rather than assuming compression implies solver compatibility.

Parallel procedures may form local triplets, consolidate locally, send ownership-bound contributions to row owners and assemble globally. Measure actual partition imbalance and communication on the intended implementation. Separate element operator evaluation, triplet production, duplicate coalescing, interpartition transfer, format conversion, solver symbolic setup and numerical iteration. If local compression moves work earlier in the timeline, report the full generation-to-accepted-operator time as well as each phase; comparing only the final conversion can give a misleading speedup. Do not treat local SciPy addition as evidence that a particular MPI or PETSc assembly strategy scales.

## Acceptance procedure

Freeze a reference mesh, basis ordering, boundary conditions, material parameters, exact implementation versions and known expected quantities. Run a small independent exact or high-accuracy operator test with asymmetric weights and nonuniform field values. Inject a synthetic duplicate and a synthetic missing ID into a deliberately disposable test generation; require the validator to hold either. Verify that changing decomposition preserves the intended operator within the approved tolerance before measuring throughput or increasing concurrency. Capture actual per-process working-set peaks within safe limits and retain load-balancing evidence. Repeat on a representative, sanitized preproduction mesh and distinguish solver tolerance from assembly tolerance: a well-converged solve with the wrong assembled operator still fails the scientific gate.

For changes in index width, compression approach, partition order or ownership policy, require a fresh generation and matching coverage manifest plus physical invariants and residual check. If a failure is detected, discard the candidate operator rather than editing it in place, retain the input and assembly traces without private scientific data, and roll back the assembly path to its last accepted version. Do not deploy a faster matrix construction that cannot establish both element coverage and correct mathematical accumulation.

## Related engineering guides

- [PETSc MPIAIJ preallocation and assembly qualification](/writing/petsc-mpiaij-preallocation-assembly-qualification/) — distributed matrix preallocation and assembly phases.
- [SciPy sparse shortest-path edge qualification](/writing/scipy-sparse-shortest-path-edge-qualification/) — different semantics for graph duplicates and explicit zeros.
- [SciPy SuperLU column-ordering fill acceptance](/writing/scipy-superlu-column-ordering-fill-acceptance/) — structural input and factor memory.
- [HPC Applications](/applications/) and [Reference Library](/library/).
