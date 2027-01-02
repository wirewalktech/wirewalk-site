---
layout: post
title: "SciPy overlap-add convolution: qualify finite-signal shard seams"
seo_title: "SciPy Overlap-Add Convolution: Shard and Tail Tests"
description: "Verify linear FIR convolution length, cross-shard overlap, endpoint tails and phase alignment before distributing long scientific signal processing workloads."
summary: "Use a direct convolution oracle and impulse-sensitive tests to prevent distributed FIR processing from dropping the contributions that cross chunk boundaries."
date: "2027-01-01T19:31:30-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-overlap-add-convolution-shard-seams/
tags: [SciPy, Python, Signal Processing, Scientific Computing, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A multi-hour instrument trace, distributed acoustic sensing stream or geophysical time series can exceed the memory budget of a single process. A common optimization splits the input into chunks and performs fast Fourier transform-based finite impulse response filtering in parallel. The operations can all finish successfully while the assembled result loses valid contributions at shard boundaries. A downstream correlation or arrival-time estimate then receives an artifact tied to the administrative file boundary, not the instrument.

This is not an IIR state-transfer problem. A linear finite impulse response convolution has a finite support that allows a block-oriented assembly, provided every contribution is included exactly once. The [SciPy 1.17.0 overlap-add API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.oaconvolve.html) and [direct convolution API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.convolve.html) define the operations used below. The fixture was executed locally with real arrays; it is not an MPI, file-service or throughput benchmark.

## Establish the global convolution contract

Assume a finite input x of N samples and an FIR h of M coefficients, with zero outside the finite sequences. Linear full convolution spans N+M-1 output samples. At global output index j, the sum includes every term x[i]h[j-i] for valid input and kernel indices. Neither the FFT's padded size nor the stored block length determines the result's physical timestamp.

A block representing input indices [lo, hi) contributes a full convolution of length hi-lo+M-1 whose first sample belongs at global index lo. The last M-1 output samples from a block overlap the beginning of the next block's contribution. In an overlap-add assembly those contributions must be **added**, not concatenated and not overwritten by whichever worker finishes last.

The final block still contributes an M-1 sample tail beyond the input end. A downstream consumer that needs a shorter interval should select that interval after full assembly according to its filtering/time-origin contract. Applying `same` separately on every block does not yield the same result as selecting the appropriate centered global range; edge behavior and phase offsets can vary with block length and the kernel's parity.

A different valid strategy is overlap-save, which reads a preceding interval and keeps only correctly supported outputs. Do not mix a tail-add policy with overlap-save's trimming policy. Record any periodic, reflective or otherwise physical boundary extension explicitly; the simple zero-extension fixture here is not a general boundary filter.

## Run the direct-oracle fixture

In a private scratch directory, save the following as `scipy_overlap_add.py`. The deterministic signal contains a pair of spikes near the first boundary and a shortened final shard. The kernel is a normalized symmetric window, making its sum one. The reference uses direct linear convolution rather than FFT, which provides an independently calculated operation within SciPy. The negative control discards every block tail and does not add overlapping contributions.

```python
import numpy as np, scipy
from scipy.signal import oaconvolve, convolve

rng = np.random.default_rng(2027)
n, m, block = 1133, 17, 128
x = rng.normal(size=n)
x[block-1:block+1] += [5,-4]  # stress the seam
h = np.hanning(m)
h /= h.sum()
reference = convolve(x,h,mode="full",method="direct")
out = np.zeros(n+m-1)
bad = np.zeros_like(out)
for lo in range(0,n,block):
    v = x[lo:lo+block]
    q = oaconvolve(v,h,mode="full")
    out[lo:lo+q.size] += q
    bad[lo:lo+v.size] = q[:v.size]
good_error = np.max(np.abs(out-reference))
bad_error = np.max(np.abs(bad-reference))
tail_error = np.max(np.abs(out[n:]-reference[n:]))
impulse = np.zeros(n); impulse[block-1] = 1
z = oaconvolve(impulse,h,mode="full")
print(f"NumPy {np.__version__}; SciPy {scipy.__version__}; length={n}, kernel={m}")
print(f"output={out.size}; tail={out.size-n}; blocks={(n+block-1)//block}")
print(f"overlap-add max error={good_error:.3e}; discarded-tail error={bad_error:.3e}")
print(f"final tail max error={tail_error:.3e}; sum error={abs(out.sum()-x.sum()):.3e}")
assert good_error < 1e-12 and tail_error < 1e-12 and bad_error > 1e-2
assert abs(out.sum()-x.sum()) < 1e-11
assert np.allclose(z[block-1:block-1+m], h, rtol=0, atol=1e-12)
```

Executed locally January 1, 2027 (ET):

```console
$ python scipy_overlap_add.py
NumPy 2.3.5; SciPy 1.17.0; length=1133, kernel=17
output=1149; tail=16; blocks=9
overlap-add max error=4.441e-16; discarded-tail error=7.582e-01
final tail max error=1.110e-16; sum error=0.000e+00
```

The normalized kernel lets the total full-output sum serve as a consistency check against the input sum. It is necessary in this particular fixture but insufficient to prove sample alignment. The separate full-array `oaconvolve` impulse test confirms the kernel alignment convention; the assembled random signal with a seam spike is the shard reconstruction checked against the direct oracle at every output index. It does not establish that all chunk lengths, kernels or production traces achieve the same error.

If a real input has missing samples, NaNs or infinities, define the scientific imputation, masking or rejection policy before using FFT methods. The SciPy reference warns that nonfinite input can contaminate FFT-based convolution results broadly. An all-finite fixture must not be generalized to a missing-data workflow. Floating-point output, quantization, calibration, units and kernel coefficient order should be part of the versioned pipeline contract.

## Translate the fixture into a distributed acceptance run

Choose an actual representative input with a known acquisition sample interval and time origin. Preserve its immutable source version and the kernel digest. Do not test by overwriting a production dataset. Build a direct baseline on an appropriately small representative window: for a continuous longer trace include enough context to reconstruct the comparison slice, rather than declaring zeros at an interior boundary.

Run a one-worker full calculation, then an explicit two-shard calculation with a seam near an impulse or sharp transient, then the candidate scheduler or distributed-execution layout. For each block record first and last input indices, output interval, kernel ID and numerical precision. Verify that input intervals exactly cover the input without gaps or overlap before processing. If duplicate input is used for an overlap-save scheme, separately assert its output ownership rule.

If workers emit block contributions as files, have a coordinator validate every manifest entry, assemble by global index and reject missing or duplicate shard IDs. Retry idempotently: retrying a task should replace an uncommitted staged contribution, not add the same contribution twice to the accumulated output. A single failed shard may affect neighboring output, so mark the final product incomplete until every expected block is represented. Use a stable accumulation order when the required reproducibility makes it worthwhile; different reduction order can produce small floating-point differences.

Check an entire small oracle array, seam neighborhoods spanning at least M-1 samples, initial and final tails, impulse/group delay alignment and a representative scientific observable such as the peak cross-correlation lag. Apply both absolute noise floor and relative tolerances selected for the data before the comparisons. Verify integer sample indices, not just approximate timestamps. If the kernel is centered and the consumer trims to input length, document its anchor convention for even and odd lengths.

## Tune block size after validating reconstruction

For B input samples per shard, the contribution array contains B+M-1 values. A smaller B increases task count, file metadata, FFT startup and output-overlap traffic. With no fusion, the extra contributions exceed the unique final output by (number of shards minus one) times M-1 samples. This is a count model, not a filesystem throughput measurement. When the kernel is large relative to B, several contributions can overlap at one global output index; an implementation that only remembers the immediately preceding tail may not suffice.

For comparison, use the same data, dtype, kernel, edge policy, output ownership, storage layout and accepted results. Measure total elapsed time from input open to validated output close, maximum process memory, bytes read/written, contribution assembly time and worker completion spread. Compare local scratch staging with the shared parallel filesystem separately. A fast worker kernel can be offset by remote reads, duplicated output writes and assembly reduction. Record process/thread counts and actual CPU binding; avoid oversubscribing both array workers and numerical-library threads.

Promote only configurations that pass the oracle, full-length, seam/tail and science gates at the target precision. Roll back by restoring the accepted block-size/ownership policy and regenerating from the immutable source. Keep the incomplete candidate artifact isolated for debugging.

## Related engineering guides

- [SciPy streaming SOS filter state](/writing/scipy-sos-streaming-filter-state-acceptance/) covers the different problem of carrying IIR state across boundaries.
- [SciPy Gaussian filtering with slab halos](/writing/scipy-gaussian-filter-halo-slab-qualification/) covers finite spatial neighborhoods rather than linear output contributions.
- [SciPy FFT worker and spectral batch validation](/writing/scipy-fft-worker-spectral-batch-validation/) provides a complementary execution-sizing workflow.
- [HPC Applications](/applications/) and the [Reference Library](/library/) organize the scientific workflow guides.

Related engineering method: [SciPy polyphase resampling: preserve the output lattice across shards](/writing/scipy-polyphase-resampling-shard-phase-qualification/).
