---
layout: post
title: "NumPy phase unwrapping: reconcile winding across scientific record shards"
seo_title: "NumPy unwrap: Parallel Phase Winding and Seam Validation"
description: "Validate one-dimensional phase unwrapping across HPC signal shards with predecessor halos, cumulative winding reconciliation and independent physical checks."
summary: "A native NumPy fixture tests parallel local unwrapping followed by a boundary-state prefix scan, with deliberate wrap seams and randomized splits."
date: "2027-01-02T02:33:32-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-phase-unwrapping-shard-qualification/
tags: [NumPy, Scientific Signals, Phase, Parallel Processing, Benchmarking]
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

The phase of a simulated oscillation, a complex frequency response or a coherent measurement is frequently reported modulo one full rotation. Analysis of the accumulated phase excursion, instead of the wrapped angle, matters for estimating propagation, identifying discontinuities and extracting frequency from time-dependent phase. A wrapped sample alone does not contain its winding count. Chunking a long record into scheduler-sized jobs can reset this count at every shard, creating apparent jumps that never occurred in the original process. Individual outputs can look plausible when plotted separately. Stitching them without a boundary contract is scientifically unsafe.

The [NumPy 2.3 unwrap API](https://numpy.org/doc/2.3/reference/generated/numpy.unwrap.html) documents discontinuity handling along a selected axis, the configurable period and the threshold behavior: the default half-period threshold cannot be reduced by passing a smaller discontinuity setting. This article qualifies one finite one-dimensional trace with period 360 degrees, the default discontinuity rule and known adjacent physical increments smaller than half a rotation. It is not a method for arbitrary multidimensional phase recovery, phase estimation with undersampled signals, or proving an instrument's calibration. The fixture runs natively on NumPy 2.3.5.

## Treat the winding count as a dependency, not a shard-local property

For a finite wrapped sequence with a common period P and trusted acquisition order, the correction at sample k is determined by the adjacent pair of wrapped samples k-1 and k under the selected unwrap rule. The accumulated phase relative to sample zero is the sum of those corrected differences. Each shard owns outputs in the half-open interval [a,b). It must read the wrapped sample at a-1 if a is greater than zero, then evaluate unwrap over that predecessor and the owned input. The predecessor is context, not an additional owned result. The first shard instead starts at the initial wrapped value. The result is unique only relative to an initial branch choice; a physically calibrated absolute phase anchor has to come from the experiment.

A parallel scan makes this dependency scalable. Each worker first computes its local result relative to the first value in its enlarged input range, along with the local terminal-minus-initial displacement. The ordered exclusive sum of the preceding shards' terminal displacements, plus the common initial phase, is the anchor for the current shard. Add that anchor to its relative result, and drop the predecessor output on every shard except the first. The predecessor is now equal to the previous worker's final value under the same phase convention, while each physical sample appears once. The scan can be implemented as a separate small metadata pass or a distributed prefix operation, provided the manifest retains the exact acquisition order. It is not an unordered reduction or a per-shard modulo normalization.

For the demonstrated case the arithmetic and period are exactly representable in float64, so an exact equality test is sensible. For real-valued radian records over billions of points, accumulation error, very large winding counts, and floating-point precision in forming corrected differences need analysis. An application can retain an integer number of complete turns plus a wrapped residual instead of converting the complete accumulated angle to one ever-growing floating-point quantity. The integer representation itself needs a checked range. Keep such an implementation separately validated against the library's half-period and threshold convention, especially at the boundary; this guide does not offer a replacement unwrap implementation.

## Reproduce the phase and seam fixture

Save this as unwrap_shards.py. The 19-sample synthetic phase is known before wrapping, so the whole-record library call can be compared with an independent physical truth rather than simply accepted as correct. The first shard contains one sample and several seams cross actual branch resets. The script uses one additional input sample per noninitial shard and a prefix of terminal displacements. It additionally repeats the correctness check at 64 deterministic random choices of split positions.

```python
import numpy as np
truth=np.array([170,200,240,280,320,360,400,440,480,520,
                550,600,640,680,720,760,800,840,880],dtype=float)
P=360.
wrapped=(truth+P/2)%P-P/2
cuts=[0,1,6,10,15,len(truth)]
def local(a,b):
    start=a-1 if a else a
    u=np.unwrap(wrapped[start:b],period=P)
    return u-u[0], float(u[-1]-u[0])
def join(boundaries):
    blocks=[local(a,b) for a,b in zip(boundaries,boundaries[1:])]
    totals=np.array([d for _,d in blocks])
    anchors=wrapped[0]+np.r_[0.,np.cumsum(totals[:-1])]
    return np.concatenate([anchor+rel[int(i>0):]
                           for i,((rel,_),anchor) in enumerate(zip(blocks,anchors))])
naive=np.concatenate([np.unwrap(wrapped[a:b],period=P)
                      for a,b in zip(cuts,cuts[1:])])
whole=np.unwrap(wrapped,period=P)
got=join(cuts)
print('NumPy',np.__version__)
print('owned lengths:',np.diff(cuts).tolist())
print('naive max error (deg):',float(np.max(abs(naive-truth))))
print('stitched max error (deg):',float(np.max(abs(got-truth))))
assert np.array_equal(whole,truth) and np.array_equal(got,truth)
rng=np.random.default_rng(12)
for _ in range(64):
    split=sorted(rng.choice(np.arange(1,len(truth)),size=5,replace=False))
    assert np.array_equal(join([0,*split,len(truth)]),truth)
print('PASS: 64 additional deterministic shard partitions')
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python unwrap_shards.py
NumPy 2.3.5
owned lengths: [1, 5, 4, 5, 4]
naive max error (deg): 720.0
stitched max error (deg): 0.0
PASS: 64 additional deterministic shard partitions
```

The naive maximum error, 720 degrees, represents two full turns, not a small numerical residual. The corrected result matches the known sequence exactly, including the one-sample first shard. The randomly selected partitions establish that the procedure did not merely fit one convenient boundary. They do not establish behavior on nonfinite data, a missing record interval, a period other than 360, or a physically aliased signal. Preserve the random seed, input truth, NumPy version and chosen axis when sharing this fixture.

## Admit real records before scheduling large workers

Freeze acquisition or simulation step IDs, timestamps, phase units, axis, dtype, wrap interval and period, and document whether zero is calibrated or arbitrary. Confirm that every logical acquisition sample appears exactly once. For each shard record its first and last global indices, predecessor ID, checksum of the relevant input generation and the threshold policy. Ensure an overlap refers to the preceding sample in the same channel, not to the last element of a flattened tensor or a different trajectory. A missing predecessor, duplicated logical ID, non-monotonic timestamp or conflicting units stops processing; don't invent an interpolation or silently start a new zero phase branch to recover a clean plot.

Use sanitized subsets with known drift, wrap crossings in both directions, a hard phase discontinuity, constant segments, repeated values, singleton shards and seams at the first and last admissible pair. Test independently against a whole-record reference when the subset fits in memory. Also test an intentionally ambiguous trace that can represent more than half a period of motion between samples. An unwrap algorithm cannot recover the actual winding from that pair without additional physical information. Correct acquisition cadence, physical smoothness bounds or an independent calibrated phase measurement may resolve such ambiguity. Equality to a library's result is not evidence that the physical interpretation is right.

Nonfinite samples and missing time intervals need a separately qualified scientific policy. A user may choose rejection, a documented unknown phase interval, or recalibration at a later segment using an external anchor. Do not pretend an additive prefix propagates reliable phase through an unknown gap. Test the selected policy against known interrupted traces. Explicitly check the exactly half-period case and use tolerance informed by sensor noise and what the observable requires; the worked input avoids this ambiguity. If differentiating phase for instantaneous frequency, compare the derivative on both sides of every seam, including its true sample spacing. A constant offset could cancel within a derivative window but fail across a seam, or bias an absolute phase measurement.

## Measure the decomposition rather than the small fixture

For J nonempty shards containing N total samples, predecessor overlap adds J-1 requested input elements per channel in the logical model. Fragmented storage layouts may cause substantially greater physical read amplification. Coordinate read granularity with the underlying array and filesystem chunks. Account for local scratch or recomputation of local relative phase, one terminal contribution per shard and channel, the global prefix pass, and final writes. If large multi-channel arrays are distributed along time, each participating channel retains its own boundary state. Independent channels may instead be allocated separately with no time-shard synchronization, a particularly useful comparison.

Record accepted samples per second end to end, the memory use of the actual transform and state representation, input retrieval costs, communication and tail latency at the scan barrier. Hold the source generation, dtype, period and time ordering fixed. On a nonproduction allocation compare a complete per-channel job with progressively finer time sharding using the same scientific acceptance tolerances; pin worker/thread placement to allocated cores and do not infer line-rate storage transfer from logical payload. Use distinct scratch output generations and never modify the captured wrapped record.

## Acceptance and rollback

Approve a new layout only after exact input coverage, initial anchor provenance, reference agreement on representative subsets, seam derivative checks and a domain-defined physical ambiguity test pass. Include prefix order and per-shard start/end metadata in the output release manifest. Compare under repeat and worker restart; a retried worker may publish one accepted contribution for its logical shard, never a second prefix increment. Preserve the previous validated phase generation and immutable source so a failed seam or precision check can be rolled back to a known accepted serial or distributed profile. Separate retrieval failures from scientific ambiguity; never overwrite original instrument data while diagnosing either.

## Related engineering guides

- [SciPy SOS streaming filter state acceptance](/writing/scipy-sos-streaming-filter-state-acceptance/) — a different cross-boundary numerical dependency.
- [SciPy polyphase resampling shard phase qualification](/writing/scipy-polyphase-resampling-shard-phase-qualification/) — output lattice and halo ownership.
- [NumPy reduction accumulator and layout accuracy](/writing/numpy-reduction-accumulator-layout-accuracy/) — numerical aggregation.
- [HPC Applications](/applications/) and [Reference Library](/library/).
