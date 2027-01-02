---
layout: post
title: "SciPy polyphase resampling: preserve the output lattice across shards"
seo_title: "SciPy resample_poly: Distributed Rational Resampling Phase Validation"
description: "Test rational-rate scientific signal resampling with phase-aligned halos, global sample ownership and seam correctness before scaling across workers."
summary: "A native SciPy fixture contrasts independent shard resampling with reference-aligned crop windows for a specified 3:2 rational conversion."
date: "2027-01-02T01:31:56-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-polyphase-resampling-shard-phase-qualification/
tags:
- SciPy
- Scientific Signals
- Polyphase FIR
- Parallel Processing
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

Resampling a large record changes the time lattice on which every downstream observation is defined. Examples include aligning diagnostic channels on a common clock, transforming simulation probes into a fixed analysis cadence and conditioning experimental sensor streams before computing spectra. A rational conversion of three output samples per two input samples cannot be parallelized reliably by simply splitting at convenient storage boundaries and concatenating individually resampled blocks. At an odd source offset the local phase starts again at the wrong point relative to the global output lattice. Even at a phase-aligned boundary each filter needs appropriate neighboring samples. Both errors can contaminate scientific comparisons without causing exceptions or obvious gaps in the file.

The [SciPy 1.17.0 resample_poly documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.resample_poly.html) describes rational polyphase resampling, FIR filtering, boundary padding and the interpretation of custom coefficient arrays at the effective upsampled rate. The [upfirdn reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.upfirdn.html) documents the distinct API that performs upsampling, FIR filtering and downsampling. Neither API alone assigns distributed sample ownership or guarantees seamless concatenation of separately called blocks. A local SciPy 1.17.0 fixture below checks one deliberately compact symmetric FIR and constant zero padding. It does not qualify anti-alias attenuation, all SciPy padding modes, all coefficient choices, or production-sized streaming performance.

## Create an output ownership contract

Freeze the input sample origin, clock convention, sample count, sampling rate, channel layout and data generation. Let U and D be coprime positive integers defining the output-to-input rate ratio, with a shared origin. The output index j corresponds to the input coordinate j times D divided by U on the same time axis. A worker owns an input core interval from a inclusive to b exclusive. Assign its output interval from ceil(a U / D) inclusive to ceil(b U / D) exclusive, using exact integer arithmetic for enormous sample indices. In this convention, neighboring input intervals yield disjoint adjacent output intervals and the final exclusive boundary is ceil(N U / D), where N is the complete logical input sample count. A different signal contract may shift phase or crop delay, in which case the ownership equations must change consistently.

The core interval is not the filter's full input. Compute enough input halo on each side for every owned output stencil under the actual coefficient length, up/down ratio, centering and true record boundary policy. Align the enlarged local starting input index s to a multiple of D (for already reduced U/D). Then s U / D is an integer and the local output zero can be associated with that global output index. With sufficient halo, retain just the local outputs corresponding to the core-owned interval. For this illustrative symmetric length-seven FIR at ratio 3:2, four input samples of halo on each side are conservatively enough for the tested blocks. Do not copy that four-sample halo to a different FIR or mode. Larger windows, asymmetric filters, custom delay handling and nonlocal padding statistics need separate derivations. For example, a padding policy using a global record statistic cannot be approximated independently at every shard without first defining exactly which statistic is applied.

## Native phase and seam fixture

Save this as `polyphase_blocks.py`. The 24-sample synthetic waveform contains both rising and falling structure, and the first core boundary is an odd input index. The compact FIR is specified directly so the test isolates phase, endpoint and crop behavior rather than comparing automatically designed coefficients. It has not been selected for a particular physical anti-alias requirement. The independent whole-record SciPy call is the decomposition reference using the same filter definition, not an independent mathematical verification of SciPy's filtering algorithm. Use a separately derived or calibrated spectral oracle for scientific filter admission.

```python
import numpy as np, scipy
from scipy.signal import resample_poly
from math import ceil
x = np.array([0,1,3,5,4,2,0,-2,-4,-5,-3,-1,
              1,4,3,0,-3,-4,-1,2,6,5,2,-1],dtype=float)
up, down = 3,2
h = np.array([1,2,3,4,3,2,1],dtype=float)/16
def run(a):
    return resample_poly(a,up,down,window=h,padtype='constant')
whole = run(x)
naive = np.concatenate([run(x[:7]),run(x[7:])])
blocks=[]
for a,b in zip([0,7,13],[7,13,len(x)]):
    start=max(0,a-4)
    start-=start%down  # preserve the global output phase
    stop=min(len(x),b+4)
    first=ceil(a*up/down)
    last=ceil(b*up/down)
    off=start*up//down
    blocks.append(run(x[start:stop])[first-off:last-off])
joined=np.concatenate(blocks)
print('SciPy',scipy.__version__)
print('full and naive lengths:',len(whole),len(naive))
print('admitted block lengths:',[len(b) for b in blocks])
print('max residual:',format(np.max(np.abs(joined-whole)),'.3g'))
print('naive prefix mismatch:',not np.allclose(naive[:len(whole)],whole))
assert len(whole)==36 and len(naive)==37
assert len(joined)==len(whole) and np.allclose(joined,whole,atol=1e-12,rtol=0)
assert not np.allclose(naive[:len(whole)],whole)
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python polyphase_blocks.py
SciPy 1.17.0
full and naive lengths: 36 37
admitted block lengths: [11, 9, 16]
max residual: 0
naive prefix mismatch: True
```

The whole-call result contains 36 samples. Calling resample_poly on the two naive input blocks independently yields 37 total samples, and even its first 36 are not the reference. The actual three-worker simulation owns output lengths 11, 9 and 16, totaling 36, and its maximum difference from the whole-record call is zero for this fixture. The implementation uses the same constant-zero padding behavior as the full record at actual endpoints; interior artificial boundaries are excluded by conservative halo and cropping. The result demonstrates the chosen partition rule for this fixture, not all signals or all filter modes.

## Validate numerical and scientific behavior separately

A decomposition can exactly reproduce a bad filter. Before timing a production profile, derive or specify the filter's passband, stopband, allowed delay, transient handling and required amplitude accuracy at the physical sampling frequencies. Test known impulses, steady-state sinusoids at approved passband frequencies, tones beyond the new Nyquist boundary, constant and ramp inputs, representative discontinuities and input near both true record endpoints. Compare the time coordinate and amplitude of each accepted output with a full-record reference on a small data set and a separate scientific frequency/phase check. Where SciPy accepts a custom filter, confirm its normalization convention for the selected ratio using trusted documentation and explicit response calculation.

Exercise many decomposition boundaries, not just multiples of D; test odd block sizes and prime lengths, short blocks comparable with the filter support, singleton and entirely nonfinite channels under an explicit missing-data policy. If a pipeline treats missing input as zero, interpolates it or carries a mask, the policy must be stated and validated for the global scientific problem. Do not substitute synthetic zeros at every interior boundary. Reject output overlap, uncovered intervals, unexpected time-origin shifts or payload lengths. Use exact integer index calculations in the manifest; for a very large record a floating-point ceil of a rational coordinate can be off by one even if small tests pass.

## Benchmark the accepted path

Let the core length be B and the actual per-side input halo be H for an interior block. Ignoring phase alignment and true endpoints, the input read amplification is approximately (B+2H)/B, while the nominal output payload grows by U/D relative to the input sample count at the same dtype and channel count. Aligning the enlarged window may add up to D-1 further input positions on one side, and repeated source reads can cause additional cache/storage pressure. Those are modeled values; real I/O depends on storage chunk layout, read caching and the actual implementation. Use bounded working sets and local read-only source copies or approved scratch output.

Measure input retrieval and decode, resampling, crop/reconciliation, output write and scientific checks separately, retaining end-to-end accepted records per second and per-channel error. Compare the same filter, axis, dtype, padding, thread/rank placement and physical clock convention. A faster block layout that silently shortens output, changes filter coefficients, discards too much edge data or lowers anti-alias rejection fails admission. Scheduler admission should include the actual expanded working set and a cap on independent concurrent channels; adding ranks can multiply halo reads and contention.

## Rollback gate

Keep the original sampled record immutable. Write each proposed output generation to a new destination with complete sample-ID manifests and filter/version metadata. Reconcile its global coverage, compare against the small analytical and decomposition reference, then test downstream scientific observables on a sanitized representative record. If any seam mismatch, spectral requirement or clock check fails, discard that generation and revert to the previously accepted single-record or distributed resampler profile. Preserve failure logs and filter/version metadata without exposing private samples. Do not splice outputs from different phase policies into the same generation.

## Related engineering guides

- [SciPy overlap-add convolution seam qualification](/writing/scipy-overlap-add-convolution-shard-seams/) — convolution ownership at block boundaries.
- [SciPy SOS streaming filter state acceptance](/writing/scipy-sos-streaming-filter-state-acceptance/) — state transfer for a different filter model.
- [SciPy FFT worker validation](/writing/scipy-fft-worker-spectral-batch-validation/) — spectral batch correctness.
- [HPC Applications](/applications/) and [Reference Library](/library/).
