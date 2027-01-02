---
layout: post
title: "Scikit-learn IncrementalPCA: size batches without losing the scientific subspace"
seo_title: "Scikit-learn IncrementalPCA Batch Size and Subspace Validation"
description: "Benchmark IncrementalPCA for large simulation ensembles with memory-mapped batches, a full-SVD reference and held-out reconstruction checks."
summary: "Choose batch geometry using reconstruction error and principal subspace equivalence, not singular-vector signs or fit time alone."
date: '2027-01-01T09:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scikit-learn-incremental-pca-batch-subspace-hpc/
tags: [scikit-learn, Python, PCA, SVD, CPU, Memory]
content_type: How-to
domain: HPC application performance
application: scikit-learn
app_family: scientific-computing
---

Principal component analysis often reduces the dimensionality of CFD ensembles, reduced-order models and high-dimensional instruments before subsequent analysis. If the snapshots no longer fit into memory, fitting an incremental approximation on batches is worth evaluating. The scientific question is whether the retained subspace and held-out reconstruction preserve the information needed by downstream models, not whether the fit merely completes.

Scikit-learn 1.8.0 documents [IncrementalPCA](https://scikit-learn.org/1.8/modules/generated/sklearn.decomposition.IncrementalPCA.html) as a batchwise singular-value method; its algorithm bounds working data by batch size and feature count rather than retaining every sample. It does not independently scale each feature before the decomposition. Compare with the same release's [full PCA solver](https://scikit-learn.org/1.8/modules/generated/sklearn.decomposition.PCA.html). The small synthetic fixture here was executed locally with Python 3.12.16, NumPy 2.3.5 and scikit-learn 1.8.0; no actual simulation ensemble performance is claimed.

## Design an equivalent experiment

Freeze the number of retained components, feature ordering and preprocessing. If physically distinct quantities need nondimensionalization or standardization, derive preprocessing parameters using training data only and preserve them with the model. Use an independent set of simulation trajectories or instruments as a holdout. Randomly splitting adjacent time steps can overstate generalization if those steps are strongly correlated.

Choose a representative smaller reference that can fit a conventional full SVD inside an approved compute-node memory allocation. For incremental fitting, control the snapshot order, the batch boundaries and the exact sample count. Ensure each batch meets the selected component-count requirements; arrange the final short batch deliberately. A memory map permits controlled reads from the training dataset, but the decomposition still needs dense working buffers and may incur page faults.

## Gate the approximation

Save as `pca_gate.py`. The synthetic training and holdout arrays share a four-dimensional latent model; the measurement compares projection operators, which are insensitive to individual component sign flips. It checks orthogonality, sample count and the relative norm of the held-out reconstruction error. The stated acceptance criteria are specific to this well-separated synthetic subspace.

```python
import numpy as np
import sklearn
from sklearn.decomposition import PCA, IncrementalPCA
from tempfile import TemporaryDirectory
from pathlib import Path

rng = np.random.default_rng(27)
W = rng.normal(size=(4, 32))
train = rng.normal(size=(2048, 4)) @ W
train += 0.01*rng.normal(size=train.shape)
test = rng.normal(size=(256, 4)) @ W
test += 0.01*rng.normal(size=test.shape)

ref = PCA(n_components=4, svd_solver="full").fit(train)
def err(model):
    restored = model.inverse_transform(model.transform(test))
    return np.linalg.norm(restored-test) / np.linalg.norm(test)
P = ref.components_.T @ ref.components_
with TemporaryDirectory() as tmp:
    path = Path(tmp) / "train.npy"
    np.save(path, train)
    mapped = np.load(path, mmap_mode="r")
    for batch in (64, 256):
        model = IncrementalPCA(n_components=4)
        for first in range(0, len(mapped), batch):
            model.partial_fit(mapped[first:first+batch])
        Q = model.components_.T @ model.components_
        assert model.n_samples_seen_ == len(mapped)
        assert np.allclose(model.components_ @ model.components_.T,
                           np.eye(4), atol=1e-10)
        assert np.linalg.norm(P-Q, ord=2) < 0.01
        assert err(model) <= 1.05 * err(ref)
        print(f"batch={batch}; samples={model.n_samples_seen_}; gates=PASS")
    del mapped
print(f"scikit-learn {sklearn.__version__}")
```

The following is the actual local correctness run, with native-library thread limits fixed for repeatability.

```console
$ export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
$ python pca_gate.py
batch=64; samples=2048.0; gates=PASS
batch=256; samples=2048.0; gates=PASS
scikit-learn 1.8.0
```

This fixture builds the input arrays in memory to create reproducible data; it is not an out-of-core memory benchmark. The mapped file is read-only and removed with its temporary directory. In a real pipeline, generate or stage the snapshots independently of the fitting process, and transform evaluation data in bounded chunks. Hold out enough samples to detect failure on rare physical regimes. For modes whose singular values are nearly equal, subspace comparisons are more meaningful than expecting components in exactly the same order. Evaluate actual quantities of interest, for example reconstruction of an important pressure-gradient feature, not just aggregate norm.

## Sweep batch size under a fixed allocation

Repeat with a fixed training file and latent dimension while varying only the batch size. In this manual partial-fit loop, the slice size determines the batch; a constructor value is not a substitute. Use fresh processes for independent fit runs, and record wall time, maximum resident memory, storage-read throughput, and error on the same holdout. Separate warm-cache and cold/staged data conditions instead of pretending a cache can be cleared without administrative effects. Keep BLAS limits and CPU binding fixed initially.

A very wide matrix may still need large singular-vector and temporary buffers; batch fitting does not remove the feature-dimension bottleneck. If the full-SVD reference is infeasible even at representative reduced size, use a stated alternative reference and avoid claiming full-SVD equivalence. A hardware purchase or larger core allocation requires an end-to-end improvement after reading, preprocessing and transforming, not simply improved decomposition time.

Publish the chosen model alongside preprocessing and sample-order manifests. Roll back to the previous validated full or incremental pipeline if subspace or observable gates fail, then revisit batch size, sampling coverage and algorithm choice independently. Cross-check the [BLAS thread qualification](/writing/numpy-scipy-blas-fixed-solve-benchmark/) and [scientific reduction chunk-sizing guide](/writing/dask-array-chunk-task-overhead-hpc/) for the surrounding compute pipeline.

Related engineering method: [Scikit-learn: keep scientific runs together in cross-validation before scaling model selection](/writing/scikit-learn-grouped-scientific-validation-hpc/).

Related engineering method: [Scikit-learn randomized SVD: qualify range capture and reconstruction residuals](/writing/scikit-learn-randomized-svd-range-residual-qualification/).
