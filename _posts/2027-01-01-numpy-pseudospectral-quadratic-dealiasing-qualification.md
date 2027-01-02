---
layout: post
title: "NumPy pseudospectral solvers: qualify quadratic FFT dealiasing"
seo_title: "NumPy FFT: Test Quadratic Dealiasing and Mode Padding"
description: "Verify FFT mode ordering, normalized coefficient transfer and nonlinear alias suppression before scaling pseudospectral scientific solvers across ranks."
summary: "A deterministic nonlinear spectral derivative exposes aliasing that a fast FFT or invertible transform does not reveal."
date: "2027-01-01T19:31:30-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-pseudospectral-quadratic-dealiasing-qualification/
tags: [NumPy, FFT, Pseudospectral Methods, Scientific Computing, Benchmarking]
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

A solver that computes spectral derivatives can produce a numerically stable-looking field while coupling the wrong Fourier modes. This happens when a nonlinear product generates frequencies beyond the discrete grid's representable bandwidth: a product sampled on the same grid wraps those frequencies into other bins. Increasing the speed of an FFT, replacing a CPU backend with a GPU backend, or distributing its transpose does not fix the nonlinear discretization.

The acceptance problem is distinct from timing an FFT or verifying its round trip. Establish that the nonlinear term produces the intended **projected** coefficients, then measure the larger temporary grid and communication needed to compute them. The source contract here is the [NumPy 2.3 Fourier transform documentation](https://numpy.org/doc/2.3/reference/routines.fft.html) and its [frequency-bin function](https://numpy.org/doc/2.3/reference/generated/numpy.fft.fftfreq.html). A local NumPy 2.3.5 fixture verifies a small analytic periodic case.

## Define modes before specifying array slices

A real periodic field on a physical interval of length L uses the wavenumber 2 pi k / L, with integer k. On an even N-point grid, the complex FFT output contains the zero bin, positive frequencies up to N/2-1, and the negative-frequency region beginning at the Nyquist bin. The example omits the Nyquist coefficient entirely; a real solver must state its Nyquist convention, including how it handles an odd derivative of that mode.

The transform normalization is part of the numerical contract. The fixture uses `norm="forward"`, which divides the forward transform by its length and leaves the inverse unscaled. This makes transfer between grids easier to reason about: a fixed Fourier coefficient has the same amplitude at either representable length. With a different normalization, grid-size-dependent scale factors may be necessary. The normalization must be consistent in both directions.

To compute a periodic quadratic product, coefficients on the retained N grid can be transferred into a larger transform workspace, transformed into physical space, multiplied, transformed back, then restricted to the original retained bandwidth. For the even N used here, the padded size M is 3N/2, and the Nyquist coefficient is excluded. This is a specific quadratic alias-control convention: a cubic or nonpolynomial operation, different retained mask, odd sizes, or multiple nonlinear compositions requires its own derivation.

For example, take a field containing mode 10 and mode 7 on N=24. Squaring generates mode 20 and mode 17 among other terms. At N=24 they wrap to negative-frequency bins -4 and -7. These bins lie inside the retained spectrum and are subsequently differentiated as if they were valid low-frequency content. On the padded M=36 grid, these particular wrapped frequencies cannot contaminate the retained range |k| below 12. The fixture deliberately includes an alias-sensitive case rather than a smooth single low mode that would pass both implementations.

## Run a nonlinear known-answer and negative control

Save `numpy_dealias.py` in a private directory with NumPy 2.3.5 available, or use the corresponding versioned environment and record the actual installed revision. The mode-transfer routine uses integer frequency keys instead of assuming a contiguous spectral slice maps directly between lengths. A reference is computed from analytic samples on 96 points and projected to the same target modes. All three paths use the same derivative and inverse normalization, leaving padding as the controlled factor.

```python
import numpy as np

N, M = 24, 36
def modes(n):
    return np.rint(np.fft.fftfreq(n) * n).astype(int)
def signal(n):
    x = 2*np.pi*np.arange(n)/n
    return np.sin(10*x) + 0.4*np.cos(7*x)
def transfer(c, source_n, target_n):
    src = dict(zip(modes(source_n), c))
    return np.array([src.get(k,0j) if abs(k) < min(source_n,target_n)/2
                     else 0j for k in modes(target_n)])
u = np.fft.fft(signal(N), norm="forward")
up = np.fft.ifft(transfer(u, N, M), norm="forward")
assert np.max(np.abs(up.imag)) < 1e-12
good = transfer(np.fft.fft(up.real**2, norm="forward"), M, N)
bad = transfer(np.fft.fft(signal(N)**2, norm="forward"), N, N)
reference = transfer(np.fft.fft(signal(96)**2, norm="forward"), 96, N)
k = modes(N)
dgood, dbad, dref = [np.fft.ifft(1j*k*q, norm="forward") for q in
                     (good,bad,reference)]
err_good = np.max(np.abs(dgood-dref))
err_bad = np.max(np.abs(dbad-dref))
idx4 = np.where(k==4)[0][0]
print(f"NumPy {np.__version__}; N={N}, pad={M}, reference=96")
print(f"|quadratic coefficient k=4|: padded={abs(good[idx4]):.6f},"
      f" unpadded={abs(bad[idx4]):.6f}")
print(f"derivative max errors: padded={err_good:.3e}, unpadded={err_bad:.3e}")
print(f"mean derivative magnitude: {abs(dgood.mean()):.3e}")
assert abs(good[idx4]) < 1e-12 and abs(abs(bad[idx4])-0.25) < 1e-12
assert err_good < 1e-11 and err_bad > 1
assert abs(dgood.mean()) < 1e-12 and np.max(np.abs(dgood.imag)) < 1e-12
```

Executed locally January 1, 2027 (ET):

```console
$ python numpy_dealias.py
NumPy 2.3.5; N=24, pad=36, reference=96
|quadratic coefficient k=4|: padded=0.000000, unpadded=0.250000
derivative max errors: padded=3.753e-14, unpadded=4.850e+00
mean derivative magnitude: 1.002e-17
```

The unpadded result is intentionally wrong for the projected nonlinear derivative. The test checks a targeted coefficient, a full complex derivative error and a near-zero mean derivative. The last check alone would miss most aliasing because nonzero spurious modes can have zero mean. These are small deterministic CPU results; they establish no performance ranking or stability guarantee for a nonlinear PDE integration.

## Extend the proof to the deployed solver

Freeze the domain lengths, integer mode conventions, precision, sample origin, retained bandwidth, nonlinear operation, time-stepping scheme and reference projection. Use a trigonometric field with low and near-limit frequencies along every decomposed dimension; include a deliberately sensitive mixed-mode interaction. For real transforms, verify reconstruction of negative modes and multidimensional Hermitian symmetry under your backend's storage convention. The dense reference should be computed on a sufficiently fine mesh, then projected before comparison. Comparing pointwise to the full unprojected analytic product tests a different equation.

Run a single-rank CPU implementation as the numerical control. Save magnitude and phase error by mode rather than only global RMS. Compare each candidate process grid and device backend, with the identical mode set and input coefficients. A distributed FFT often changes its local dimension ordering after a transpose; after transfer, confirm each global index has one owner and a unique destination, and locate the zero and Nyquist bins by global index rather than local array offset.

For a solver-relevant acceptance case also compare selected physical observables over multiple time steps, including known conserved quantities or decay rates appropriate to the equation. A low projected derivative error at one time does not guarantee global accuracy or appropriate time-step selection. Treat backend differences, reduction order and lower precision as controlled factors instead of changing all three at once.

Before the timing run, choose an absolute bound for near-zero coefficients, relative error allowance for significant coefficients, and field/observable limits based on the science. Declare failure on duplicate or missing modes, wrong Nyquist convention, amplitude changes from inconsistent transform normalization, significant aliased target coefficients or a tolerance-exceeding physical observable. Preserve a previously accepted solver configuration and reference data. Do not replace it with a faster candidate whose retained equations have changed.

## Account for padded workspace and transpose volume

For a three-dimensional quadratic transform padded by 3/2 on all axes, the modeled padded grid has (3/2)^3 = 3.375 times as many points. For example, a 256-cubed array of complex128 values occupies 256 MiB before padding; a 384-cubed complex128 array is 864 MiB. These are capacities for one full complex array, not memory measurements, and real-to-complex packing, distributed ownership and additional work arrays alter local allocations. An application that holds several padded fields, transpose buffers and coefficient staging arrays can hit a device-memory limit even when the retained grid fits comfortably.

Measure peak allocated/resident memory per rank, the slowest transform and transpose phase durations, bytes moved, temporary copy costs, and wall time per **accepted** simulation step. Include plan construction separately if it is reused across steps. Keep the physical domain, retained resolution and data precision fixed between layout comparisons. If hardware is constrained, explore backend-supported real transforms, process-grid balance or reuse of workspace only after proving the same projected nonlinear result; do not quietly remove padding to satisfy capacity.

A procurement acceptance test should include at least one upper-band interaction case and a representative full-size solver phase with the validated de-aliasing policy. Quoted FFT throughput is not a substitute for the memory/fabric and numerical requirements of that operation.

## Related engineering guides

- [SciPy FFT worker and spectral batch validation](/writing/scipy-fft-worker-spectral-batch-validation/) covers independent-transform execution tuning.
- [FFTW wisdom profile admission](/writing/fftw-wisdom-profile-admission/) addresses plan reuse and build compatibility.
- [NumPy reduction accumulator accuracy](/writing/numpy-reduction-accumulator-layout-accuracy/) covers another numerical invariant affected by execution layout.
- [HPC Applications](/applications/) and the [Reference Library](/library/) organize the scientific workflow guides.
