---
layout: post
title: "SciPy Gaussian filtering: qualify slab halos before scaling scientific images"
seo_title: "SciPy Gaussian Filter: Halo and Slab Correctness Tests"
description: "Validate finite Gaussian filter support, physical boundaries, slab seams, precision and memory before distributing large scientific image volumes."
summary: "Use a full-array reference and seam-sensitive fixture to qualify bounded-memory Gaussian smoothing before parallelizing scientific images."
date: "2027-01-01T18:32:45-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-gaussian-filter-halo-slab-qualification/
tags: [SciPy, Python, Scientific Imaging, Domain Decomposition, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A microscopy, tomography or geophysical image-processing workflow may exceed node memory even when the required smoothing operation is local. Splitting a volume into independently filtered slabs saves memory but introduces artificial boundaries. The resulting seam may be visually subtle while changing downstream segmentation or gradients. More servers do not resolve the missing scientific dependency.

This procedure targets the [SciPy 1.17.0 Gaussian filter API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.gaussian_filter.html). A small local CPU fixture tests exact reconstruction against a full-array calculation. It is not a distributed or accelerator benchmark.

## Specify the mathematical neighborhood

For an order-zero separable Gaussian filter, the sampled discrete kernel in each axis has finite width. With an explicit radius r the width is 2r+1, and the separate truncate argument does not determine that width. Sigma represents the spread in samples, not physical distance. Convert a desired physical scale by each axis spacing, and keep that conversion fixed across baseline and candidate.

Assume a domain decomposed only along axis 0. A core slab occupying rows [lo, hi) must read rows [max(0, lo-r), min(N, hi+r)). The extra rows on each side form the halo. Filter the extended slab and copy only its core results to the global output. Do not average duplicate halo results or include halo samples in the output count.

The clipping above is valid for the fixture's reflective global boundaries. Periodic wrap across a global edge requires fetching halo samples from the opposite edge rather than merely clipping the bounds. If decomposition also cuts columns or planes, halos and corner support are needed along all decomposed axes. A sequence of several filters or derivative operations can require a wider effective neighborhood or exchange after each stage.

The Gaussian filter uses intermediate arrays with the output dtype, so force an appropriate floating-point dtype instead of relying on a small integer input or output. Changing precision at the same time as decomposition makes numerical deviations difficult to attribute.

## Local known-answer and negative control

Use private empty scratch space and an approved environment. Save the following as `gaussian_halo.py`. It creates a deterministic 63-by-31 array with an impulse next to a slab boundary, uses different radii along the two axes, and checks the final shortened slab. A constant field checks the normalization and reflective boundary behavior. The no-halo configuration is an intentionally incorrect control.

```python
import numpy as np, scipy
from scipy.ndimage import gaussian_filter

rng = np.random.default_rng(2027)
a = rng.normal(size=(63, 31))
a[15, 7] += 20
sigma, radius, block = (2., 1.), (6, 3), 16
def filt(x):
    return gaussian_filter(x, sigma=sigma, radius=radius,
                           mode="reflect", output=np.float64)
ref = filt(a)
def slabbed(halo):
    y = np.empty_like(ref)
    for lo in range(0, a.shape[0], block):
        hi = min(lo + block, a.shape[0])
        l, r = max(0, lo-halo), min(a.shape[0], hi+halo)
        y[lo:hi] = filt(a[l:r])[lo-l:hi-l]
    return y
good, bad = slabbed(radius[0]), slabbed(0)
print(f"NumPy {np.__version__} | SciPy {scipy.__version__}")
print(f"shape={a.shape}, slab={block}, radius={radius}")
print(f"halo-aware max error={np.max(np.abs(ref-good)):.3e}")
print(f"no-halo max error={np.max(np.abs(ref-bad)):.3e}")
print(f"constant-field max error={np.max(np.abs(filt(np.ones_like(a))-1)):.3e}")
assert np.allclose(ref, good, rtol=0, atol=1e-12)
assert np.max(np.abs(ref-bad)) > 1e-4
assert np.allclose(filt(np.ones_like(a)), 1, rtol=0, atol=1e-12)
print("PASS: full-array agreement; missing halo rejected")
```

Actual local output, Python 3.12.16, not cluster measurements:

```text
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python gaussian_halo.py
NumPy 2.3.5 | SciPy 1.17.0
shape=(63, 31), slab=16, radius=(6, 3)
halo-aware max error=0.000e+00
no-halo max error=1.356e+00
constant-field max error=0.000e+00
PASS: full-array agreement; missing halo rejected
```

The zero observed difference here does not promise bitwise agreement for every dtype, accelerator implementation or slab shape. The fixture compares a fixed algorithm and a bounded unit-scale float64 problem. Use scientifically justified absolute and relative tolerances for actual volumes. A seam-specific error audit should compare a strip on both sides of *every* internal boundary, not simply a randomly sampled global average.

## From the known answer to a useful memory and I/O test

For a slab of thickness b and interior halo radius r, the extended read thickness is b+2r. If all other dimensions remain whole, the nominal interior-element read amplification from decomposition alone is (b+2r)/b; it ignores boundary clipping, file chunking, caching and compression. As slabs get thinner, overlap approaches the size of the useful work. A resident input and output alone take at least two arrays of the extended/core footprints respectively, with additional temporaries and workers to measure rather than assume.

For a proposed representative test, choose a bounded reference crop with physical edges and an internal feature. Preserve units, Gaussian sigma and radius, dtype, filter order, mode, and the feature mask. Compare three slab widths, first on one worker, then vary the worker count with the same input and output semantics. On a single node set a common thread cap and keep workers under the assigned cores. On an MPI application use a separately validated exchange or independent immutable halo reads; multiple identical Python launches do not create a distributed filter.

| Evidence | Acceptance use |
|---|---|
| Full-array versus stitched output on reference crop | Check all voxels and report maximum, quantiles, seam strip error and boundary error separately |
| Downstream segmentation or integrated intensity | Confirm scientific outputs within approved tolerance |
| Wall-clock processing and read/write time | Distinguish computation from file activity and assembly |
| Peak job memory and actual worker placement | Confirm demand stays within resource limits |
| Bytes requested, storage counters if available, slab count | Interpret overlap overhead and I/O amplification without claiming bytes from a geometry model |

When the original dataset is too large for a whole reference, use several manageable crops with correctly constructed physical boundaries and a controlled, larger reference strip crossing real seams. A crop edge in the middle of the global image is not a physical boundary. For a downstream threshold operation, include samples close to the threshold; small smoothing differences may change classification. Save the partition layout as part of the acceptance record along with the library versions and input hash.

Use candidate outputs in uniquely named disposable scratch files, never modify the source image. A passing correctness gate is a precondition for comparing elapsed time or recommending a worker count. Reject any candidate with mismatched seam or global-edge results, missing voxels, dtype changes, or a violated memory cap. Restore the last verified radius, mode, partition and precision, or reduce the slab widths with the correct halos. Do not silently change sigma or drop overlap just to fit an allocation.

This decomposition is complementary to the [SciPy block interpolation acceptance guide](/writing/scipy-rectilinear-interpolation-block-validation/), where scientific coordinates and bounded memory must also be preserved, and the [streaming signal filter state guide](/writing/scipy-sos-streaming-filter-state-acceptance/), where dependencies across block boundaries are carried as state rather than a finite symmetric halo.

## Primary reference

- [SciPy 1.17.0: gaussian_filter](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.gaussian_filter.html) — radius, boundary modes, per-axis settings and intermediate dtype. Accessed January 1, 2027.

Related engineering method: [SciPy connected components: qualify labels across volume slabs](/writing/scipy-connected-components-slab-stitching/).

Related engineering method: [SciPy distance transforms: prove a physical-radius halo before tiling](/writing/scipy-capped-distance-transform-halo-qualification/).

For a separate declaration-level check, use the [scientific partition ownership and halo audit](/guides/partition-ownership-audit/) for one-dimensional contiguous output slabs and clipped input neighborhoods before executing this numerical seam fixture.
