---
layout: post
title: "SciPy streaming filters: preserve IIR state across scientific data blocks"
seo_title: "SciPy sosfilt Streaming IIR: HDF5 Blocks, Filter State and HPC Validation"
description: "Validate chunked causal filtering against a monolithic reference and reject state resets before parallelizing large sensor or simulation time series."
summary: "Qualify a bounded-memory, stateful filtering workflow that retains sample order and numerical continuity at storage block boundaries."
date: '2027-01-01T10:26:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-sos-streaming-filter-state-acceptance/
tags: [SciPy, Python, Signal Processing, Scientific Data, HDF5, HPC]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
---

Scientific time series often outgrow a single process's comfortable memory budget. A simulation may write thousands of observation channels over millions of timesteps; an instrument campaign may archive many independent sensor records. Chunked filtering makes reads and temporary arrays smaller, but an infinite impulse response filter has history. Treating every chunk as an independent filter can introduce artificial transients at every seam and subtly change the scientific signal.

The [SciPy 1.17.0 sosfilt reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.sosfilt.html) documents cascaded second-order sections, the time axis, initial delay state and returned final state. If an initial state is omitted, filtering starts at rest and no final state is returned. A chunked implementation that passes the previous block's final state into the next block can reproduce the continuous causal computation. The small CPU fixture here was executed with Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0; no disk, GPU or cluster throughput was measured.

## Separate filter semantics and storage geometry

Decide whether the physical method requires causal filtering, zero-phase filtering, or independent per-record filtering. The following procedure is for causal filtering; independently applying a forward-backward filter to file chunks is not an equivalent replacement. Maintain the same sampling frequency, filter coefficients, sample order, initial conditions and dtype. For regularly spaced time coordinates, check the monotonicity of timestamps and expected sample spacing before filtering. Gaps, reordered samples or a sampling-rate change require an explicit domain policy instead of silently filling them or preserving an invalid delay state.

Choose a time block length that fits the memory allocation. For an array shaped (channels, time), filtering the last axis creates separate section delay state for each channel. Partition whole independent channels between workers when possible; keep a channel's time blocks sequential within their own chain. Time partitioning across multiple workers requires a more elaborate state-propagation algorithm and independent verification. Storage chunks that are convenient for fast I/O need not equal the filter work block.

## Prove continuity on deliberately uneven block boundaries

Save as `sos_gate.py`. It creates two synthetic channels sampled at 2 kHz, with low and high frequency components, and applies an eighth-order, 100 Hz low-pass Butterworth filter. Four thousand and ninety-seven samples force an uneven last block in each candidate. The full-length solution starts with zero state. Each correct streaming candidate uses the final delay state from its predecessor. The negative control resets to zero at every boundary and must be rejected.

```python
import numpy as np
import scipy
from scipy.signal import butter, sosfilt

fs=2000
t=np.arange(4097)/fs
x=np.vstack((np.sin(2*np.pi*17*t)+.2*np.sin(2*np.pi*700*t),
             .3+np.sin(2*np.pi*25*t)+.3*np.sin(2*np.pi*400*t)))
sos=butter(8,100,fs=fs,output="sos")
zi0=np.zeros((len(sos),x.shape[0],2))
reference=sosfilt(sos,x,axis=-1)
print(f"SciPy {scipy.__version__}; channels={x.shape[0]}; samples={x.shape[1]}")
for block in (73,512,1024):
    state=zi0.copy()
    output=[]
    reset=[]
    for lo in range(0,x.shape[1],block):
        samples=x[:,lo:lo+block]
        y,state=sosfilt(sos,samples,axis=-1,zi=state)
        output.append(y)
        reset.append(sosfilt(sos,samples,axis=-1))
    result=np.concatenate(output,axis=-1)
    wrong=np.concatenate(reset,axis=-1)
    assert np.allclose(result,reference,atol=1e-12,rtol=1e-12)
    assert not np.allclose(wrong,reference,atol=1e-12,rtol=1e-12)
    print(f"block={block}: carried state: PASS; reset state: REJECT")
```

Executed locally on a CPU in an isolated process:

```console
$ python sos_gate.py
SciPy 1.17.0; channels=2; samples=4097
block=73: carried state: PASS; reset state: REJECT
block=512: carried state: PASS; reset state: REJECT
block=1024: carried state: PASS; reset state: REJECT
```

In this test, preserving state matched the monolithic causal reference within the declared tolerance; resets introduced differences. No speedup or physical sensor accuracy is implied. A real channel must additionally validate passband response, stopband leakage, phase or timing error, and downstream observables. If a steady-state initial condition is scientifically appropriate, [sosfilt_zi](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.sosfilt_zi.html) computes a step-response steady-state delay vector; do not replace zero-state initialization without changing the reference accordingly.

## Build a restartable HPC processing chain

First stage a small known-good public or synthetic recording off production storage, including gaps and a deliberately interrupted worker. Persist a checkpoint with the channel identifier, sample offset after the last valid output, coefficient hash, dtype, input identity and corresponding final delay state. Publish output blocks using atomic file replacement or another explicit commit protocol supported by the staging filesystem. Do not checkpoint past a partially written output; recovery must either recompute that block from its prior delay state or restore a matched committed state and output.

Compare several storage-aligned and nonaligned time block lengths under a fixed concurrency budget. Record input read time, filtering time, result write time, peak memory and sample coverage in separate counters. For the production-like fixture use bounded-size output writes rather than the small reference's in-memory list accumulation. Run one whole-channel reference on a reduced scientific dataset, with tolerances at start, end and every chunk seam; include a restart across the least convenient boundary.

Only then raise the number of independent channel groups or increase the number of nodes processing distinct records. Accept the new geometry when the filtered sample count, validity masks, scientific response, time-domain seam error and replay condition pass, and measured valid samples per allocated hour improve. Keep the previously qualified block length, output namespace and filtering settings for rollback.

For storage layout and follow-on work see [Dask array chunk overhead](/writing/dask-array-chunk-task-overhead-hpc/), [h5py MPI metadata correctness](/writing/h5py-mpi-collective-metadata-validation/) and [SciPy FFT worker spectral validation](/writing/scipy-fft-worker-spectral-batch-validation/).

Related engineering method: [SciPy overlap-add convolution: qualify finite-signal shard seams](/writing/scipy-overlap-add-convolution-shard-seams/).

Related engineering method: [NumPy phase unwrapping: reconcile winding across scientific record shards](/writing/numpy-phase-unwrapping-shard-qualification/).
