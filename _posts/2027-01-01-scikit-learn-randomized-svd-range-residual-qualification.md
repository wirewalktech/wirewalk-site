---
layout: post
title: 'Scikit-learn randomized SVD: qualify range capture and reconstruction residuals'
seo_title: 'Scikit-learn Randomized SVD: Oversampling, Residual and Subspace Tests'
description: Qualify randomized truncated SVD using full-reference residuals, spectral gaps, basis projectors and repeated seed trials before timing HPC compression.
summary: A native randomized-SVD fixture detects poor range capture despite orthogonal outputs and shows why repeated singular vectors can rotate.
date: "2027-01-01T22:36:16-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scikit-learn-randomized-svd-range-residual-qualification/
tags:
- scikit-learn
- Randomized SVD
- Scientific Computing
- Low Rank
- Benchmarking
content_type: How-to
domain: HPC application performance
application: scikit-learn
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Large matrices of simulation snapshots or instrument observations are often compressed into a low-rank basis before reduced-order modeling, visualization or downstream uncertainty analysis. An exact dense singular value decomposition can be expensive when only a small number of leading modes matters. A randomized truncated SVD is worth evaluating, but its approximation parameters are part of the scientific and HPC contract. A decomposition that returns the requested vector dimensions and an orthonormal basis can still capture the wrong range of the data, especially when stochastic sampling is too narrow or the spectrum decays slowly.

Scikit-learn 1.8's [randomized_svd API](https://scikit-learn.org/1.8/modules/generated/sklearn.utils.extmath.randomized_svd.html) documents the target rank, oversampling, power iterations, normalization, transposition, random state and outputs for a randomized fixed-rank approximation. Its underlying [randomized_range_finder reference](https://scikit-learn.org/1.8/modules/generated/sklearn.utils.extmath.randomized_range_finder.html) describes approximate range construction. The fixture here uses the native scikit-learn 1.8.0 and NumPy 2.3.5 implementation, a deliberately constructed 80-by-60 synthetic matrix and a full dense SVD oracle. It is an accuracy qualification, not a timing or memory benchmark, and no actual simulation snapshots were used.

## Separate the target rank from the approximation controls

Specify a matrix M whose rows are scientific observations or degrees of freedom according to the declared convention, with a fixed column ordering, units and preprocessing. For a real m by n matrix, the rank-k truncated SVD approximation is U_k diag(s_k) V_k^T, where the columns of U_k and rows of V_k^T are orthonormal. The full SVD gives the optimal Frobenius-norm rank-k approximation: the optimal residual norm is the square root of the sum of squares of all discarded singular values. This lower bound is useful because a realistic compression has nonzero unavoidable residual unless the original matrix is rank k or lower.

The randomized method samples an approximate range and factors a smaller projected matrix. The target rank sets the number of returned components; the oversampling parameter increases the number of random directions explored before truncation. These extra directions are not extra accepted scientific output modes. The number of power iterations and their normalization strategy affect the quality and computational work of the approximation, particularly for a slowly decaying spectrum. The API offers explicit choices; do not interpret an automatic option as an invariant across matrix shapes. Pin the settings and concrete version for each run.

Randomization also creates a repeatability question. Fix the random state and matrix preprocessing for a controlled regression pilot. Then evaluate several seed values against the same independent accuracy envelope rather than selecting the seed that happens to produce the best result. A repeatable seed can make an inaccurate approximation repeatable. Explicitly identify any input centering, scaling or weighting; randomized_svd decomposes the supplied matrix rather than implicitly implementing a scientific covariance or centering policy. Do not compare SVD of centered and uncentered arrays as the same target.

There is a separate distinction between matching a vector and matching its subspace. Singular-vector signs are arbitrary, and a repeated singular value permits an orthonormal rotation within its invariant singular subspace. If a rank cut splits a repeated or almost-degenerate group, the chosen rank-k subspace itself may not be uniquely meaningful. Use a spectral gap appropriate to the intended physical mode set, expand the retained group or report subspace uncertainty. Avoid rejecting a valid rotated basis solely for not matching column-by-column. Conversely, orthogonality alone says nothing about capturing the correct singular directions.

## Native full-reference test with a deliberately weak candidate

Construct the synthetic matrix with known singular values: 12, 12, 8, 6, 4 and 55 descending smaller values, with deterministic random orthonormal left and right factors. Keep k=4, which retains the repeated leading pair together and has a gap to the first discarded value. A full SVD independently determines the unavoidable residual norm. The weak configuration intentionally uses no oversampling or power iteration, while the second explores a larger set of directions with three normalized power iterations. Both use one fixed library random state. They are not assumed to satisfy any particular timings.

Save as `sklearn_randomized_svd.py`. The ratio compares the actual rank-k residual norm to the optimal full-SVD residual. The projector compares the candidate left subspace to the complete reference left subspace, invariant under sign and rotation inside that span. Also test orthogonality and explicitly rotate the leading equal-singular-value pair to demonstrate the difference between an individual-vector metric and a subspace metric.

```python
import numpy as np, sklearn
from sklearn.utils.extmath import randomized_svd
rng=np.random.default_rng(57)
q=np.linalg.qr(rng.normal(size=(80,60)), mode="reduced")[0]
v=np.linalg.qr(rng.normal(size=(60,60)))[0]
s_known=np.r_[12.,12.,8.,6.,4.,np.linspace(3.5,.3,55)]
A=(q*s_known)@v.T
k=4
U0,s0,V0=np.linalg.svd(A,full_matrices=False)
optimal=np.linalg.norm(s0[k:])
def metrics(p):
    u,s,vt=p
    resid=np.linalg.norm(A-(u*s)@vt)/optimal
    projector=np.linalg.norm(u@u.T-U0[:,:k]@U0[:,:k].T)
    orth=np.linalg.norm(u.T@u-np.eye(k))
    return resid,projector,orth
weak=randomized_svd(A,k,n_oversamples=0,n_iter=0,random_state=6)
good=randomized_svd(A,k,n_oversamples=16,n_iter=3,
                    power_iteration_normalizer="QR",random_state=6)
print(f"scikit-learn {sklearn.__version__}; NumPy {np.__version__}; shape={A.shape}")
print(f"optimal residual={optimal:.6f}")
for label,p in [('weak',weak),('good',good)]:
    m=metrics(p)
    print(f"{label}: residual ratio={m[0]:.6f}; projector={m[1]:.6f}; orthogonality={m[2]:.3e}")
R=np.array([[0.,-1.],[1.,0.]])
rot=U0[:,:2]@R
print(f"rotated repeated pair: column delta={np.linalg.norm(rot-U0[:,:2]):.6f}; projector delta={np.linalg.norm(rot@rot.T-U0[:,:2]@U0[:,:2].T):.3e}")
assert np.allclose(s_known,s0,atol=1e-12)
assert metrics(good)[0] < 1.01 and metrics(good)[1]<.1
assert metrics(weak)[0]>metrics(good)[0]+.1
assert metrics(weak)[1]>metrics(good)[1]+.5
assert metrics(good)[2]<1e-12
assert np.linalg.norm(rot@rot.T-U0[:,:2]@U0[:,:2].T)<1e-12
```

Actual local execution January 1, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 python sklearn_randomized_svd.py
scikit-learn 1.8.0; NumPy 2.3.5; shape=(80, 60)
optimal residual=16.224106
weak: residual ratio=1.254303; projector=1.989958; orthogonality=1.538e-15
good: residual ratio=1.000001; projector=0.004722; orthogonality=1.803e-15
rotated repeated pair: column delta=2.000000; projector delta=1.093e-16
```

Both candidate bases satisfy a small orthogonality residual, yet the weak configuration has a much larger reconstruction residual ratio and projector difference. It would have passed an orthogonality-only check. The corrected candidate closely approaches the optimal rank-k residual while still retaining nonzero approximation/truncation error. The repeated pair's rotated columns differ by a sizable amount although the projector is unchanged numerically. Those measurements belong only to this synthetic matrix, fixed seed, dtype and settings, not a claim that every three-iteration configuration will achieve these metrics. The direct full SVD oracle itself has ordinary floating-point error.

## Extend from a small test to a science-shaped validation

Pick an approved staged matrix or a representative subset, preserving row and column identity and weights from the physical model. Record the complete matrix construction process, centering/scaling, input precision, missing-data handling, decomposition rank and choice of reference. Center separately when the scientific question calls for a covariance-based PCA rather than SVD of raw data. For an operator constructed from multiple snapshots, record snapshot selection, mesh alignment, field units and any weighting by cell volume or time duration. Compare the same represented matrix across candidates; compression cannot fix an upstream misalignment of physical values.

Where matrix size permits, use a direct full SVD reference. Calculate a relative excess reconstruction residual against the optimal rank-k norm, actual retained singular values and an external per-field or per-snapshot error. For exact rank-k cases, the optimal residual is zero; use an absolute residual or normalize by a nonzero declared input norm rather than divide by zero. For a scientific basis, validate the relevant left or right subspace (or both when required for downstream projection) using principal angles or orthogonal projectors rather than column signs. The fixture forms small dense projector matrices for clarity; at scale compute subspace distances from products of the skinny orthonormal matrices. For equal-size orthonormal bases the squared Frobenius projector distance equals 2k minus twice the squared Frobenius norm of their cross product, with a small negative roundoff clipped only for evaluating that nonnegative mathematical quantity. This avoids constructing an m-by-m projector solely for validation.

For large matrices beyond a full reference, use multiple small accepted reference slices or synthetic known-spectrum cases that match the production-shaped spectrum, plus an independently repeatable residual estimate or blocked direct residual norm as resources permit. A projected coefficient comparison may hide losses concentrated in unrepresented physical regions or fields, so validate reconstruction errors for distinguished observables (e.g., modal amplitudes, energy in the retained physical subspace, features near a boundary). Validate important downstream calculations on held-out snapshots. If a physical mode gap is weak, assess sensitivity to rank changes and to justified changes in sample selection. Do not claim a particular low-rank basis generalizes to unobserved conditions solely because it reconstructs the fit matrix.

Perform a staged parameter sweep varying oversampling first, then power iterations and normalization as carefully justified. Use fixed candidate sequences, repeat multiple predetermined seeds and retain failures, so selection does not depend on one fortunate draw. If the basis is used for a downstream iterative solver, measure convergence under identical initial state and physical tolerances and include projection, basis construction and reconstruction costs. Define acceptance thresholds for target rank, residual ratio, orthogonality, angle or projection error and physical downstream metrics *before* benchmarking.

## Budget oversampling and actual matrix passes

A dense m by n float64 matrix contains 8mn bytes of payload; the skinny sampled subspace with q = k + oversamples directions has an approximate m-by-q or n-by-q representation depending on orientation, plus projected factors, random vectors and implementation workspaces. For m=1,000,000 and q=128, one dense m-by-q float64 array is 1.024 GB of decimal payload before copies. This is a dimensional model, not measured memory consumption of the scikit-learn routine. Actual memory depends on matrix representation, algorithmic transposition, normalization and LAPACK operations. Check both sparse and dense intermediate storage under a constrained test allocation rather than assuming sparse input means sparse basis matrices.

Power iterations require extra applications of the data matrix and its transpose; on out-of-core or distributed paths, repeated passes can dominate even if the final projected SVD is inexpensive. On a single node, inspect data access/decoding, threaded matrix operations and library workspace. Scikit-learn's routine is not itself a distributed solver; a framework that shards the matrix must preserve row and column semantics and demonstrate correct collective reductions. If a common shared node runs many independent fits, cap underlying numerical-library threads before starting workers to avoid oversubscription and compare throughput at equal resources. Measure setup, input I/O, peak memory, accepted complete basis time and representative downstream execution separately. No timing is inferred from the fixture.

Rollback to the last accepted full-reference or validated approximation when a candidate fails accuracy, spectral-gap interpretation, seed robustness or the physical output gate. Do not compensate for a weak randomized basis by silently changing the number of retained modes, sample data or calibration fields. An architecture decision to reduce the numerical work is justified by stable compression quality and verified downstream utility at acceptable cost.

## Related engineering guides

- [Scikit-learn IncrementalPCA](/writing/scikit-learn-incremental-pca-batch-subspace-hpc/) addresses a different batchwise decomposition and memory problem.
- [SciPy shift-invert eigenpair qualification](/writing/scipy-eigsh-shift-invert-eigenspace-acceptance/) covers independent spectral-band and multiplicity checks.
- [Joblib scientific ensemble memory mapping](/writing/joblib-memmap-scientific-ensemble-workers/) addresses worker memory reuse and resource control.
- [HPC Applications](/applications/) and the [Reference Library](/library/) organize scientific numerical performance procedures.
