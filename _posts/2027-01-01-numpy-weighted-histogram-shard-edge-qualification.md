---
layout: post
title: 'NumPy weighted histograms: qualify shard edges, normalization and accumulation'
seo_title: 'NumPy Histogram: Distributed Bin Edges, Density and Weight Precision'
description: Qualify shared histogram bins, precise boundary rules, partition ownership and accumulation dtype before normalizing distributed scientific histograms.
summary: A native weighted-histogram fixture catches per-shard density averaging, excluded-weight gaps and silent integer overflow.
date: "2027-01-01T22:36:16-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-weighted-histogram-shard-edge-qualification/
tags:
- NumPy
- Scientific Statistics
- Histogram
- Data Reduction
- Benchmarking
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Many HPC science workflows reduce distributed observations to a population histogram: residence times, particle energies, mesh-cell volumes, uncertainty samples or per-cell concentrations. This reduction looks inexpensive compared with a solver, but it is often performed independently by every rank or worker, then merged before publication or downstream statistical analysis. A fast merge that sums different bin definitions, averages local densities, or overflows a narrow integer accumulator can silently change the quantity being estimated. Every individual shard can appear plausible while the global distribution is wrong.

NumPy 2.3's [histogram API](https://numpy.org/doc/2.3/reference/generated/numpy.histogram.html) accepts explicit bin edges, optional weights and density normalization. It documents that the result accumulator adopts the weights' dtype, that most bins are half-open and that the final bin includes its upper endpoint. The [histogram_bin_edges reference](https://numpy.org/doc/2.3/reference/generated/numpy.histogram_bin_edges.html) describes automatic bin-edge selection and limitations for weighted input. The fixture below ran with NumPy 2.3.5 and is a local arithmetic and library correctness test; no MPI, network or production particle workload was run.

## Define the measure, then the parallel operation

Start from the scientific definition of a bin total. For nonnegative weights representing multiplicity, mass or volume, the unnormalized value in bin j is the sum of weights assigned to that bin. Choose an increasing sequence of physical edges, in the same units as every sample. A sample exactly equal to an interior edge belongs to the bin on its right; the final upper edge belongs to the final bin. A sample outside the edge range contributes to no bin. This is a boundary convention, not a matter of floating tolerance: specify any measurement rounding, quantization or unit conversion before classification.

A normalized probability density instead divides the bin's total by the accepted total weight times its width. This distinction matters for nonuniform bin widths: equal density in two bins of different widths implies different integrated mass. A density curve can integrate to one but still assign the wrong probability mass to every interval. Depending on the physical problem, it may be inappropriate to normalize at all. A signed flux or signed statistical weight is not automatically a probability measure; if the net weight is near zero, density normalization can be unstable or uninterpretable. This guide assumes finite samples and nonnegative weights for a normalized distribution, and separately accounts for excluded entries.

Do not ask each worker to fit its own bin edges from local minimum, maximum or sample distribution and then sum arrays by position. Generate a common global edge array from declared boundaries or an approved global fit/summary pass. Freeze its binary values and units in an aggregation manifest; if different workers derive floating edges separately, even a small rounding difference can move samples that lie on thresholds. The NumPy histogram API is an in-process local operation, so a multi-rank merge must implement and verify its own explicit reduction contract.

A useful architecture is edge manifest + disjoint sample ownership -> local weighted bin totals + exclusion ledger -> global count reduction -> optional normalization -> output. The intermediate records must identify which source rows/particles, snapshot and weighting rule they represent. If overlapping halo regions in a domain-decomposed mesh contain replicas of observations, designate primary ownership before counting. Likewise, duplicate retry attempts in a distributed task system must not add another copy of the same observation. An additive histogram is not an exactly-once execution guarantee.

## Verify edge assignment, excluded weight and overflow

Save this fixture as `numpy_weighted_histogram.py`. It contains a synthetic ordered array including both exact interior edges and the final edge, unequal shard weights, two finite out-of-range values and an explicitly missing sample. The independent bin totals are 5, 12 and 24: the first bin receives weights 2 and 3, the second receives 5 and 7, and the final receives 11 and 13. Three excluded weight counts must reconcile against the complete input. A second tiny two-value test deliberately overflows uint8 weight accumulation; it does not represent a hardware limit.

```python
import numpy as np

edges = np.array([0., 1., 3., 6.])
x = np.array([-1., 0., .5, 1., 2., 3., 6., 7., np.nan])
w = np.array([7, 2, 3, 5, 7, 11, 13, 17, 19], dtype=np.int64)
shards = [slice(0, 4), slice(4, None)]

def count(x, w):
    ok = np.isfinite(x)
    return np.histogram(x[ok], bins=edges, weights=w[ok])[0]

raw = [count(x[s], w[s]) for s in shards]
merged = sum(raw)
inside = np.isfinite(x) & (x >= edges[0]) & (x <= edges[-1])
discarded = [w[x < edges[0]].sum(), w[x > edges[-1]].sum(),
             w[~np.isfinite(x)].sum()]
oracle = [5, 12, 24]
density = merged / (merged.sum() * np.diff(edges))
wrong = np.mean([h/(h.sum()*np.diff(edges)) for h in raw], axis=0)
overflow = np.histogram([.25,.5], bins=[0.,1.],
                        weights=np.array([200,100], dtype=np.uint8))[0]
safe = np.histogram([.25,.5], bins=[0.,1.],
                    weights=np.array([200,100], dtype=np.int64))[0]
print("NumPy", np.__version__)
print(f"shards={list(map(np.ndarray.tolist, raw))}; merged={merged.tolist()}")
print(f"retained={w[inside].sum()}; excluded={list(map(int, discarded))}; total={w.sum()}")
print(f"integral={np.dot(density,np.diff(edges)):.6f}; wrong-integral={np.dot(wrong,np.diff(edges)):.6f}")
print(f"max density error={np.max(np.abs(wrong-density)):.6f}")
print(f"uint8 sum={overflow[0]} vs int64={safe[0]}")
assert np.array_equal(merged, oracle)
assert np.array_equal(merged, count(x, w))
assert merged.sum()+sum(discarded) == w.sum()
assert np.isclose(np.dot(density,np.diff(edges)), 1)
assert np.max(np.abs(wrong-density))>.1
assert overflow[0]==44 and safe[0]==300
```

Actual local execution January 1, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 python numpy_weighted_histogram.py
NumPy 2.3.5
shards=[[5, 5, 0], [0, 7, 24]]; merged=[5, 12, 24]
retained=41; excluded=[7, 17, 19]; total=84
integral=1.000000; wrong-integral=1.000000
max density error=0.128049
uint8 sum=44 vs int64=300
```

Both the correct density and the deliberately incorrect unweighted average of local densities integrate to one. They disagree because the local denominators are different and because normalization is not additive. For this input, the arithmetic maximum density difference is reported; it is not representative of an arbitrary workload. A rank may contain no accepted weight at all, in which case density on that shard has no valid denominator. The raw count-first approach handles the empty partition naturally without having to invent a density for it.

The narrow-weight test deliberately exposes wraparound on a two-item synthetic example. The wider integer accumulator proves the intended sum. For real large counts, ascertain that *every* local maximum, intermediate reduction and global sum fits the chosen dtype. Casting a completed narrow histogram to a wider type cannot recover a total already wrapped locally. If weights represent fractional volumes or importance sampling probabilities, use a justified floating accumulator or explicit compensated/higher-precision reference appropriate to the scientific accuracy requirement. Floating addition is not associative: a change in decomposition or reduction tree may cause small numerical differences even when the mathematical bin mass is preserved.

## Qualify a production-shaped workflow without using production data

Use a private staging dataset that has a known particle or cell identifier, value and physical weight per record. Declare and pin Python, NumPy, BLAS/runtime environment (where relevant to the surrounding processing), package version, dtype, sample-plane precision, units, ordering and bin-edge manifest before testing. Create a serial reference on a subset using an independently written weighted interval classifier or exact integer/rational arithmetic where feasible. Confirm this reference against a small hand-computed case. The fixture above is one such case, with an explicit NaN policy; it is not a general missing-value library.

Run the existing worker program against the same immutable input in staging. Start with one worker and advance to several partitions that intentionally split the sample population in different ways. Use multiple partition shapes: uneven weights, one empty partition, repeated exact boundaries, values immediately above and below an edge at the intended storage precision, and one repeated task acknowledgement. Validate local membership IDs and counts as well as the final totals. For a physical mesh, test ownership at a rank boundary with duplicated ghost cells and verify that only the owned cells contribute. Test that an excluded or missing input cannot silently become zero weight or be coerced to a normal sample while bypassing the ledger.

For example, a weighted density with target total weight W should satisfy the discrete integral sum of density[j] times bin_width[j] equal to one, but also preserve each independent expected bin weight and the declared total excluded weight. These latter assertions catch normalization and dropped-data errors; the unit integral does not. Verify every output edge against its exact manifest rather than comparing only the number of bins. If two representations use different edge definitions, report the result as a different observable unless an explicitly conservative rebinning procedure has itself been qualified.

Validate both counts and scientific summaries derived from the histogram: for example, the integrated mass in a declared energy band, or the fraction above a physical threshold that lies on an edge. A mean or quantile reconstructed from a binned distribution is an approximation unless the underlying assumptions specify the intra-bin distribution. If a downstream requirement concerns tails, require a tail-specific accuracy check against full-resolution observations or a known controlled distribution. Changing the binning to make the histogram cheaper can change the downstream decision and is a scientific revision, not only a performance knob.

## Model buffer cost and measure the accepted work

An unnormalized weighted histogram with B bins using a 64-bit accumulator has a payload of 8B bytes. At one million bins that is approximately 8 MB per rank, or 8.192 GB of rank-local histogram payload across 1,024 ranks (decimal units), before edges, input buffers, temporary arrays, communication workspace or replicas. A global result at the coordinator still has 8 MB of count payload. These are arithmetic sizes only. A collective reduction may not actually allocate or transfer their product at one place, since that depends on the collective and topology. Check the launch resources and actual collective implementation rather than interpreting this budget as observed fabric traffic.

Local histograms perform classification and accumulation on every sample and may be limited by memory access or distribution of the bin addresses. Reducing payload by coarsening bins changes the measurement and needs scientific approval. Grouped or sparse bin representations can be worthwhile if many bins are empty, but must preserve exact edge identity and include the packing and reduction costs. Do not claim a GPU histogram advantage without a specific accelerator library, precision policy, identical test data, transfer boundaries and actual evidence. Thread contention or atomics in another implementation are not characterized by the single-process NumPy run.

In staging, record input decoding and ownership reconciliation, local histogram time, checked merge/reduction time, output serialization, rank maxima, bytes read and peak actual memory. Report values accepted per second as well as elapsed time for the whole verified workflow. Keep the denominator explicit: values loaded, values accepted, and total accepted physical weight are different measures. Use identical edges and weights when comparing configurations; hold a scientific output gate fixed. Repeat with the same data and varying shard sizes, and include realistic skew because otherwise a single heavy shard may dominate the campaign time. Parallel reductions can be reordered, so specify integer exactness or a precision-based absolute and relative tolerance per bin and for the relevant tail integrals.

A candidate is ready only after shared edges, full ownership coverage, exclusion accounting, accumulator headroom and independent bin/tail agreement hold. If one fails, preserve the raw shard records (without exposing restricted data) and revert to the last accepted accumulation/reduction configuration. Never repair a wrong result by renormalizing it to one or suppressing out-of-range evidence. The accepted artifact should include the edge manifest, selection and weight definitions, reduction dtype, per-shard IDs, global counts and all closure checks.

## Related engineering guides

- [NumPy reduction precision and layout](/writing/numpy-reduction-accumulator-layout-accuracy/) covers cancellation-sensitive numerical accumulation.
- [Pandas chunked scientific aggregation](/writing/pandas-scientific-chunk-aggregation-correctness/) covers ownership and aggregate state across chunks.
- [MPI4py rank binding and reduction validation](/writing/mpi4py-rank-binding-reduction-validation/) separates rank placement from numerical acceptance.
- [HPC Applications](/applications/) and the [Reference Library](/library/) organize scientific data processing and performance testing.
