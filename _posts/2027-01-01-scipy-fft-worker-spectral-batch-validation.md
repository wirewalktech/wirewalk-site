---
layout: post
title: "SciPy FFT: validate worker counts on batched spectral transforms"
seo_title: "SciPy FFT Workers: Spectral Batch Performance and Accuracy"
description: "Qualify SciPy real FFT worker counts on fixed multidimensional arrays, verify odd-axis inverse lengths and compare throughput within the CPU allocation."
summary: "Check forward spectra, inverse shape and numerical error before profiling FFT thread counts for scientific ensembles."
date: '2027-01-01T09:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-fft-worker-spectral-batch-validation/
tags: [SciPy, Python, FFT, CPU, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
---

A spectral workflow may have dozens of independent fields, each needing two-dimensional transforms. A process that transforms all of them at once can benefit from parallel FFT work, but assigning worker threads is not the same as changing a BLAS thread pool. Avoid silently changing the transform geometry at the same time as the CPU placement. A fast inverse transform that reconstructs the wrong number of grid points is a failed run.

This test targets Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The documentation for [real multidimensional transforms](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.fft.rfftn.html) defines the transformed axes and the worker-count limit. The [inverse transform documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.fft.irfftn.html) explains why the original final-axis length matters, especially for an odd length. The enclosed small CPU fixture was run in an isolated authoring environment; it does not measure HPC throughput.

## Freeze the spectral contract

Use a node-local compute allocation with approved memory headroom and at least two physical cores. Record the SciPy and NumPy versions, FFT backend, process CPU affinity, memory layout, strides, dtype, shape, axes and normalization. Keep the field count and grid resolution constant for the strong-scaling comparison. Record if the production solver pads grid sizes for FFT efficiency: padding can change the physical grid or require an explicitly equivalent subsequent crop.

Use a real-valued synthetic batch with a deliberately odd 127-point last axis. Transform only the last two axes, leaving the ensemble dimension intact. For a production time-domain acquisition, the same principle applies: retain the exact original sample count and sampling interval.

## Check the Fourier coefficients and reconstruction

Save the following as `fft_gate.py`. It compares the transformed array against a single-worker reference and validates the reconstructed field. The chosen relative tolerances are for this floating-point fixture, not a universal discretization error budget.

```python
import sys
import numpy as np
import scipy
from scipy.fft import rfftn, irfftn

workers = int(sys.argv[1])
n = 127
shape = (12, 64, n)
axes = (-2, -1)
x = np.random.default_rng(19).normal(size=shape)
ref = rfftn(x, axes=axes, workers=1)
z = rfftn(x, axes=axes, workers=workers)
xr = irfftn(z, s=shape[-2:], axes=axes, workers=workers)
delta = np.linalg.norm(z-ref) / np.linalg.norm(ref)
roundtrip = np.linalg.norm(xr-x) / np.linalg.norm(x)
assert z.shape == (12, 64, n//2+1)
assert xr.shape == shape
assert np.isfinite(z).all() and np.isfinite(xr).all()
assert delta < 1e-12 and roundtrip < 1e-12
print(f"SciPy {scipy.__version__}; workers={workers}")
print(f"input={x.shape}; spectrum={z.shape}; output={xr.shape}")
print("spectrum and round-trip gates: PASS")
```

The following commands and output are from the local CPU run. They test correctness only.

```console
$ export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
$ python fft_gate.py 1
SciPy 1.17.0; workers=1
input=(12, 64, 127); spectrum=(12, 64, 64); output=(12, 64, 127)
spectrum and round-trip gates: PASS
$ python fft_gate.py 2
SciPy 1.17.0; workers=2
input=(12, 64, 127); spectrum=(12, 64, 64); output=(12, 64, 127)
spectrum and round-trip gates: PASS
```

An inverse performed without the original length may instead reconstruct an even final dimension. In production, also check peak spectral coordinates for known frequencies, physical normalization and the scientific observable after the full filtering or simulation step. A round trip alone could conceal a consistently wrong choice of physical units or transform axes.

## Compare at realistic array sizes

Maintain one worker per assigned physical core as an initial upper bound, not an assumption about the optimum. For each worker limit, perform untimed warm-up of both forward and inverse operations, then alternate candidate order and repeat timed transforms. Move the input construction and the independent numerical checks outside the timed region; include output allocation consistently. Report fields per second and transform-pair elapsed time, memory high-water mark, dtype and array shape. Record separate end-to-end wall time for ingest, transforms, filtering and output.

Run a second experiment with multiple processes and fewer FFT workers per process while keeping the same total physical core budget. Distinguish the process-private copies, NUMA locality and temporary work buffers from the spectral array's nominal reduced shape. An FFT worker count does not configure BLAS or cap resource consumption by unrelated libraries. If a workload is limited by memory bandwidth or a transpose/stride pattern, a larger worker limit can fail to improve useful throughput.

## Promotion and rollback

Promote a worker geometry only when all numerical gates pass, field throughput improves on repeated realistic trials and peak memory stays within the allocation. Preserve the previous worker count and transform-axis configuration as the rollback. Revalidate after any FFT backend, runtime, architecture or precision change. Use the [fixed dense BLAS solve](/writing/numpy-scipy-blas-fixed-solve-benchmark/) to separately qualify workloads that call BLAS and [blocked-pair trials](/writing/test-hpc-benchmarks-with-blocked-pairs/) to control timing variation. For distributed FFT-heavy codes, compare the application-specific [Quantum ESPRESSO MPI pool and FFT guide](/writing/quantum-espresso-mpi-pools-fft-diagonalization/) rather than interpreting these single-process results as network scaling.

Related method: [FFTW wisdom portability and startup admission](/writing/fftw-wisdom-profile-admission/).

Related engineering method: [NumPy pseudospectral solvers: qualify quadratic FFT dealiasing](/writing/numpy-pseudospectral-quadratic-dealiasing-qualification/).

Related engineering method: [SciPy Welch spectra: preserve global segment ownership and weighting](/writing/scipy-welch-global-segment-ownership-qualification/).
