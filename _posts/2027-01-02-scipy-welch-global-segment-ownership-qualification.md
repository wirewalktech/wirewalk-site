---
layout: post
title: "SciPy Welch spectra: preserve global segment ownership and weighting"
seo_title: "SciPy Welch PSD: Parallel Segment Ownership and Count Weighting"
description: "Qualify distributed Welch power spectral density estimates with exact segment lattices, overlap-aware reads, count-weighted reduction and spectral checks."
summary: "A native SciPy fixture compares global-window partial spectra and a manual FFT reference, exposing bias from equally weighted worker means."
date: "2027-01-02T02:33:32-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-welch-global-segment-ownership-qualification/
tags: [SciPy, FFT, Signal Processing, Scientific Data, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

Spectral characterization of turbulent flow, vibration, plasma diagnostics and long sensor traces often follows expensive HPC simulations or laboratory campaigns. A Welch power spectral density estimate averages windowed periodograms over overlapping time segments. It is tempting to hand independently stored portions of a long record to several workers, compute a PSD per worker, and average these PSDs. But each worker can unknowingly establish its own segment origin, discard valid overlap segments or receive a different number of segments. Equal weighting of worker averages then changes the estimator. Increasing worker count may appear to change the physical spectral signature even when the simulation results have not changed.

The [SciPy 1.17.0 welch API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.welch.html) describes the overlapping-window, modified-periodogram procedure, averaging choices, detrending, scaling and one-sided output conventions. The [periodogram documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.periodogram.html) specifies the standalone spectral estimate. This method is for Welch's arithmetic mean, a real uniformly sampled finite signal, explicit window coefficients and full-length segments with no fabricated tail samples. Median averaging is a different statistical operation and cannot use this count-weighted merge. The worked case was actually executed with SciPy 1.17.0 and NumPy 2.3.5 on a generated trace, not a physical sensor or HPC cluster.

## Establish the global segment lattice

Record the sample rate fs, record start and length N, length L of every window, and overlap O with 0 <= O < L. The hop H is L-O. With the chosen unpadded full-window contract, count global starts 0, H, 2H and so forth while s+L <= N. The exclusive sample end for a segment is s+L; after the last complete segment, the unused tail has (N-L) modulo H samples; those do not create an additional segment. Reject N smaller than L rather than allowing library behavior for shortened input to redefine the window spacing. Choose an explicit FFT length at least L and retain it in every worker's manifest. Uniformly sampled data and an appropriate physical preprocessing contract are prerequisites here.

Give each worker responsibility for all global starts s in its half-open core [a,b). The worker must obtain the complete sample interval [s,s+L) for each owned start, including samples in the next input shard where needed. It never emits a PSD for starts outside its own core. For a shard with only one or no complete global starts, retain its exact segment ID list and zero contribution if empty, rather than inventing a partial-length normalized spectrum. Reading windows in batches can avoid repeating much of the overlap within one worker. Across workers, expanded read windows must remain bounded by the actual end of the record. This explicit layout differs from calling welch once per raw shard, even if every raw shard happens to be a multiple of the hop.

- Each segment ID is the start sample in the one declared origin.
- Each worker returns the sum of periodograms as a vector and the integer count of contributed segments.
- Reconcile both the individual IDs and the count against the expected lattice, then divide the global sum once by the total number of distinct segments.
- Check that every frequency axis, unit, detrend policy and exact window matches before summing vectors.

Averaging workers' mean spectra with equal weights works only when the scientific estimator assigns those workers appropriate equal total segment weight. The worked estimator assigns equal weight to each segment, not each worker. Overlap affects statistical dependence and the confidence interval of the estimate. Segment counts are weights for the arithmetic mean, not evidence of independent samples or independent experimental realizations.

## Native decomposition and spectral fixture

Save as welch_shards.py. The generated 41-sample record has increasing amplitude to ensure workers see substantially different energy. The Hann coefficients are explicitly constructed once rather than relying on different library default windows; the method does not claim superiority of this symmetric window. The three core boundaries deliberately create unequal ownership counts. The reference is the full-record SciPy call with the same window and sampling choices. In addition, a manual NumPy real FFT calculation checks the one-sided power density normalization for the exact even transform length in this fixture: sum of squared window coefficients, sample frequency and doubling only the non-DC/non-Nyquist bins.

```python
import numpy as np, scipy
from scipy.signal import welch, periodogram
t=np.arange(41)
x=(1+0.09*t)*np.sin(2*np.pi*t/8)+0.2*np.cos(2*np.pi*t/4)
fs,L,H=64.,8,4
w=np.hanning(L)
kwargs=dict(fs=fs,window=w,detrend='constant',scaling='density')
f,whole=welch(x,nperseg=L,noverlap=L-H,average='mean',**kwargs)
starts=list(range(0,len(x)-L+1,H))
def shard(a,b):
    owned=[s for s in starts if a<=s<b]
    spectra=[periodogram(x[s:s+L],**kwargs)[1] for s in owned]
    return len(owned), np.sum(spectra,axis=0)
partials=[shard(a,b) for a,b in [(0,13),(13,23),(23,41)]]
counts=[n for n,_ in partials]
joined=sum(s for _,s in partials)/sum(counts)
unweighted=np.mean([s/n for n,s in partials],axis=0)
oracle=[]
for s in starts:
    z=x[s:s+L]-x[s:s+L].mean()
    p=abs(np.fft.rfft(z*w))**2/(fs*np.sum(w*w))
    p[1:-1]*=2
    oracle.append(p)
print('SciPy',scipy.__version__)
print('global segment starts:',starts)
print('shard counts:',counts)
print('max weighted residual:',format(np.max(abs(joined-whole)),'.3g'))
print('unweighted differs:',not np.allclose(unweighted,whole))
assert counts==[4,2,3] and sum(counts)==len(starts)
assert np.array_equal(f,np.fft.rfftfreq(L,1/fs))
assert np.allclose(joined,whole,atol=1e-14,rtol=1e-12)
assert np.allclose(joined,np.mean(oracle,axis=0),atol=1e-14,rtol=1e-12)
assert not np.allclose(unweighted,whole)
print('PASS: weighted result matches whole-call and explicit FFT reference')
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python welch_shards.py
SciPy 1.17.0
global segment starts: [0, 4, 8, 12, 16, 20, 24, 28, 32]
shard counts: [4, 2, 3]
max weighted residual: 5.55e-17
unweighted differs: True
PASS: weighted result matches whole-call and explicit FFT reference
```

The weighted maximum absolute residual is approximately 5.55e-17 for this small floating-point case, while the unweighted worker means differ. This is an actual local numerical comparison, not an energy or throughput benchmark. For these units the density output is amplitude-unit squared per Hz; if the input represents velocity, use velocity units in interpreting the output, not voltage merely because a documentation example does. The explicit FFT reference accounts for this normalization in the fixture; it does not measure physical calibration, leakage, or spectral resolution of a real experiment. A separate scientific calibration is necessary.

## Check the physics, not just the decomposition

A production validator should use known tones at on-bin and off-bin frequencies, sufficiently long constant signals under the selected detrend setting, known-amplitude inputs and broadband noise with a documented reference or calibration. Compare the full vector and the integrated PSD over the frequency bands actually used for a decision, with tolerance appropriate for the input units and estimator. For complex-valued data or two-sided output, the frequency array and doubling convention differ; the even-length real FFT oracle above does not apply. Odd FFT lengths also have a different last-bin rule. Freeze the exact one-sided and scaling choices; spectrum and power density are not interchangeable. Do not compare peaks from distinct window, overlap, or detrend profiles as if only execution performance changed.

Test boundary placements both at and between hop positions, short cores, cores smaller than a window, irregular worker counts and an incomplete tail. Reconcile the expected start ID manifest rather than only matching a scalar segment count: a duplicate contribution and an omitted one can cancel in that count. Include slow/failed worker and retry cases under a small supervised test allocation. A worker that returns a malformed frequency vector, wrong dtype or data generation, or produces duplicate segment IDs is not eligible to contribute. A record with missing or nonuniformly spaced samples needs an explicit choice of a different estimator or a validated resampling/missing-data method before Welch's uniform time grid is assumed. Arbitrarily inserting zeros changes the scientific signal.

For long records, define a deterministic reduction or numerically stable pairwise accumulation of spectral sums; change in reduction order can produce minor rounding differences. Quantify accepted error for low-power and high-dynamic-range bands, not solely a global absolute residual dominated by the largest tone. If the goal is estimating uncertainty, use a statistical design that accounts for correlations from overlapping windows and physical dependence across the sampled process. The number of spectral windows by itself does not determine confidence bounds.

## Size CPU and storage using accepted spectra

The logical input for M full segments is M times L sample elements before reuse. Within one worker, adjacent segments share O samples, so a contiguous expanded read can reuse overlap; across workers it may read an overlapping interval again. These quantities are a geometry model, not device or filesystem measurements. For fixed N, increasing the worker count while holding L and H constant may add task-launch costs, storage requests and metadata merges without increasing the number of accepted segment estimates. Choose core sizes that align with practical storage read granularity without changing the global spectral lattice.

In an approved test allocation, stage an immutable representative trace. Compare an accepted serial call with multiple window batching and worker configurations. Control BLAS/FFT threads and allocated cores; use one thread per concurrently executing process as a reproducible starting point and vary only one placement parameter thereafter. Report accepted windows per second, wall time including read/merge time, CPU and resident memory, and physical read bytes only when the source actually supports that measurement. A small fixture passing proves correctness, not efficient FFT threading or filesystem throughput. Retain per-worker timing, physical read method and the missing/duplicate-segment logs.

## Deployment and rollback

Preserve the original raw waveform and write new spectra and ownership manifests to private scratch generations. Gate promotion on the validated lattice, identical frequency units, complete generation consistency, reference and independent physical checks, and resource budget. Reconcile retries by immutable segment IDs before a second attempt can be counted. If a configuration changes accepted spectra beyond the prescribed tolerance, retain diagnostics and roll back to the previous accepted window, read layout and reduction plan. Do not overwrite a baseline scientific result to conceal a disagreement.

## Related engineering guides

- [SciPy FFT worker spectral batch validation](/writing/scipy-fft-worker-spectral-batch-validation/) — FFT placement and reference checks.
- [SciPy overlap-add convolution shard seams](/writing/scipy-overlap-add-convolution-shard-seams/) — a different window-ownership problem.
- [SciPy polyphase resampling](/writing/scipy-polyphase-resampling-shard-phase-qualification/) — scientific time-grid changes.
- [HPC Applications](/applications/) and [Reference Library](/library/).
