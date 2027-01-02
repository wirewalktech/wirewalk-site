---
layout: post
title: "MATLAB pagemtimes: qualify complex Gram matrices and page identity"
seo_title: "MATLAB pagemtimes: Complex Conjugation and Page-Mapping Validation"
description: "Validate MATLAB R2025b complex page products, conjugate transpose, batch identity and broadcast dimensions before scaling scientific matrix workloads."
summary: "A deterministic NumPy arithmetic oracle rejects transpose-only products and relabeled pages that still pass basic size or positive-definiteness checks."
date: "2027-01-02T03:31:25-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/matlab-pagemtimes-complex-page-identity-qualification/
tags: [MATLAB, Linear Algebra, Complex Matrices, Scientific Computing, GPUs, Benchmarking]
content_type: How-to
domain: HPC application performance
application: MATLAB
app_family: scientific-computing
reference_topics: [applications, accelerators, parallel-programming, benchmarking]
---

An ensemble of frequency-response, electromagnetic field or modal analyses can contain hundreds of independent complex matrices. Computing products for each member is a natural batched workload, suitable for a MATLAB client CPU, independent workers, or a supported GPU array. Before choosing a backend, distinguish the mathematical product from its scheduling and storage layout. A faster matrix multiply using a plain transpose instead of a conjugate transpose computes a different quantity. A batch layout that silently broadcasts or relabels pages can return individually reasonable matrices associated with the wrong physical cases.

The [MATLAB R2025b pagemtimes reference](https://www.mathworks.com/help/releases/R2025b/matlab/ref/pagemtimes.html) describes multiplication of corresponding matrix pages, explicit transposition choices, multiplication of one matrix with every page, and compatible-size implicit expansion of higher page dimensions. It also documents support for GPU and distributed arrays through the applicable Parallel Computing Toolbox capabilities. This qualification uses finite complex double arrays with three dimensions and independent two-column Gram matrices, then checks an intentionally wrong product and a page relabeling. It does not establish the performance of MATLAB, its parallel products, or any GPU. The native MATLAB environment was not available locally; a separate NumPy oracle was executed.

## Establish algebra and page ownership independently

Let X_k be a complex matrix of m rows and n columns for physical case k. The Gram matrix G_k = X_kᴴ X_k uses the conjugate transpose, and its diagonal entries are sums of squared complex magnitudes. For any complex vector v of length n, vᴴ G_k v equals the squared Euclidean norm of X_k v, so G_k should be Hermitian and positive semidefinite in exact arithmetic. These are useful invariants for calibration matrices, projection methods and spectral data. They are not a universal acceptance criterion for arbitrary products: a different physical inner product may require a validated metric or quadrature weight, and arbitrary A B products need not be Hermitian.

The second contract is the identity of every page. MATLAB uses the first two dimensions for the matrix indices and subsequent dimensions for page indices; in a three-dimensional case, X(:,:,k) is the matrix associated with index k. Maintain a checked manifest mapping that index to physical case, parameter combination and source identity. A change in collection order or a failed worker returning a stale page may preserve both shape and Hermitian structure while moving results to the wrong experiment. Validate a per-page independent value or digest of expected inputs and compare with an identity-aware baseline, not an arbitrary aggregate over all pages.

Higher-dimensional page layout adds a separate danger: a singleton page dimension can broadcast over compatible dimensions and yield combinations of inputs that were not intended to be paired. Expansion is correct when cross-combination is the explicit scientific question, and wrong when matching cases should be multiplied one-to-one. Assert intended sizes, axis definitions and output cardinality before calling the library. Do not infer pairing from a product that happened to execute without an error.

## Reproduce a batched complex arithmetic oracle

Save as matlab_pages_fixture.py. The small fixture uses three distinct complex matrices, each with three rows and two columns. In NumPy the leading array axis is the batch index, whereas the corresponding MATLAB matrix pages occupy the last dimension in this case. The scalar reference separately computes every complex inner product. It is compared with batched matrix multiplication; Hermitian and positive-definiteness checks supplement it. One negative control removes the conjugation. Another deliberately permutes the matrices while leaving the declared case identifiers unchanged. Finally, splits of unequal size are compared with the whole batch.

The following terminal block is real NumPy 2.3.5 output. This bounded arithmetic test is not a MATLAB run or a CPU/GPU speed comparison.

```python
import numpy as np

# NumPy batch dimension first; MATLAB page dimension last.
X = np.array([[[1+1j, 2-1j],[0+2j,3+0j],[1, -1j]],
              [[2-1j, 0+3j],[1-1j,-2],[3,1+1j]],
              [[1+2j, 1],[0,1-1j],[-1j,2]]],dtype=np.complex128)
ids = ["case-A", "case-B", "case-C"]

def product(x):
    return x.conj().swapaxes(-1,-2) @ x

# Scalar inner-product oracle independent of batch matmul.
oracle = np.array([[[sum(x[k,i].conjugate()*x[k,j]
                         for k in range(3))
                      for j in range(2)] for i in range(2)] for x in X])
gram = product(X)
np.testing.assert_array_equal(gram,oracle)
np.testing.assert_array_equal(gram,gram.conj().swapaxes(-1,-2))
assert (np.linalg.eigvalsh(gram) > 0).all()
assert np.array_equal(product(X[:1])[0], gram[0])
assert np.array_equal(product(X[1:]), gram[1:])
wrong_transpose = X.swapaxes(-1,-2) @ X
assert not np.array_equal(wrong_transpose,gram)
permuted = product(X[[2,1,0]])
assert not np.array_equal(permuted,gram)
print("NumPy",np.__version__)
for case,g in zip(ids,gram):
    print(f"{case}: trace={g.trace().real:.0f}, G12={g[0,1]}")
print("transpose-only rejected:", not np.array_equal(wrong_transpose,gram))
print("relabelled pages rejected:", not np.array_equal(permuted,gram))
print("scalar oracle, Hermitian, PSD, shard replay: PASS")
```

```console
$ python matlab_pages_fixture.py
NumPy 2.3.5
case-A: trace=22, G12=(1-10j)
case-B: trace=31, G12=(-2+7j)
case-C: trace=13, G12=(1+0j)
transpose-only rejected: True
relabelled pages rejected: True
scalar oracle, Hermitian, PSD, shard replay: PASS
```

The test matrices contain small integer-valued real and imaginary parts, so these Gram products can be compared exactly in complex double arithmetic. They have distinct traces and off-diagonal terms, and all pass the genuine Hermitian and positive-definiteness tests. The page-permutation error can also pass those mathematical checks individually, making it essential to retain the mapping. Real scientific matrices may be rank-deficient, so the correct general property is positive semidefiniteness, not strict positivity. Small negative eigenvalues due to rounding require a meaningful scale-aware tolerance and should not automatically trigger a hardware diagnosis.

## Reproduce the native MATLAB baseline

Use a site-approved R2025b installation, a unique test directory and bounded synthetic arrays before loading private engineering cases. Record the exact installed release, device and backend details for subsequent runs, the class and dimensions of inputs, the case-order manifest and the intended conjugation convention. The reference procedure below is an unexecuted MATLAB candidate using the documented API. It reproduces the logical arrays from the NumPy fixture in MATLAB dimension order, checks the result against scalar products, and checks the required page count. No assumed MATLAB output is shown.

```matlab
version
X = complex(zeros(3,2,3));
X(:,:,1) = [1+1i,2-1i; 0+2i,3; 1,-1i];
X(:,:,2) = [2-1i,0+3i; 1-1i,-2; 3,1+1i];
X(:,:,3) = [1+2i,1; 0,1-1i; -1i,2];
caseIds = ["case-A","case-B","case-C"];
assert(size(X,3) == numel(caseIds));
assert(numel(unique(caseIds)) == numel(caseIds));
G = pagemtimes(X,'ctranspose',X,'none');
assert(isequal(size(G),[2 2 3]));
for k = 1:size(X,3)
    A = X(:,:,k);
    R = complex(zeros(2));
    for i = 1:2
        for j = 1:2
            R(i,j) = sum(conj(A(:,i)).*A(:,j));
        end
    end
    assert(isequal(G(:,:,k),R));
    assert(isequal(G(:,:,k),G(:,:,k)'));
end
```

For these exact values the scalar products are representable, and equality is a convenient baseline gate. For a real production workload use a predeclared norm-scaled tolerance, and compare diagonal energies, selected off-diagonal phases and a physically interpretable downstream result, in addition to the residual between the two product implementations. For a GPU or distributed trial, qualify the same arithmetic and data class on the approved backend and use bounded gathering of outputs for the small reference check. Do not gather a production-sized batch simply because the small check did so. If single precision is proposed, treat it as a distinct accuracy experiment with its own tolerances rather than a silent performance setting.

A further native failure test should form products with `'transpose'` in place of `'ctranspose'`, and separately reorder page slices while retaining the original case order. The admission check should reject both. Include an unequal-size shard plan and a singleton page dimension test for any expanded higher-dimensional product actually used. For a pairwise product of different inputs, validate both manifests before multiplication and confirm the projected output dimensions; a three-dimensional single-batch self-product does not by itself validate the joining logic for independently generated inputs.

## Size memory and accepted scientific work, not calls

For a complex double batch of P matrices of size m by n, the input X has an idealized dense value footprint of 16 m n P bytes, and G contains 16 n² P bytes. That is a capacity accounting starting point, not measured resident memory or an upper bound: library temporaries, transposition, transfer staging, output copies and worker runtimes can add to live data. Measure peak live memory and actual transfer time on the candidate backend. Keep page chunks small enough to accommodate all concurrent allocations, and record when arrays are created, copied, synchronized, validated and released.

Start with one accepted CPU batch, then vary batch size or worker/device assignment individually. Preserve physical case identities across chunks and verify all pages when the experiment is still small. Report accepted matrices per wall-clock time including required transfer, computation, synchronization and validation, with a separate kernel-oriented timing only when correctly bounded and explicitly identified. A worker that completed a multiply but produced a stale or invalid page has performed zero accepted scientific products for that page. Include memory, data movement, and site capacity or licensing constraints as verified locally. Do not extrapolate backend speed or supported configurations from this small numerical kernel or from the scalar oracle.

## Acceptance and rollback

Admit a configuration only if the numerical baseline, conjugation check, output shape and cardinality, manifest-aware page values and application-level observables agree within the approved precision budget. Reject an unintended broadcast, swapped case, unexplained phase error, or an unbounded gather before attempting larger batches. Preserve the original scientific input and case manifest; quarantine derived products and restore the accepted CPU or serial-page backend on failure. Re-run the bounded test before resuming expensive ensemble jobs. Related guides cover [MATLAB GPU transfer and compute benchmarking](/writing/matlab-gpu-transfer-compute-benchmark/) and [codistributed array partition validation](/writing/matlab-codistributed-array-partition-validation/). Their transfer and placement checks complement this independent complex product and page identity contract.
