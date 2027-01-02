---
layout: post
title: "SciPy bootstrap: preserve paired observations across resampling workers"
seo_title: "SciPy Paired Bootstrap HPC: Resampling Identity and Batch Memory"
description: Validate paired scientific observations, resampling RNG replay, worker partitions and confidence interval aggregation before scaling SciPy uncertainty estimates.
summary: A native SciPy bootstrap fixture detects destroyed pairing, tests batch-size invariance in the installed release and replays explicit resampling draws.
date: "2027-01-02T00:33:24-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-paired-bootstrap-resampling-admission/
tags:
- SciPy
- Statistics
- Uncertainty Quantification
- Ensemble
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

Statistical resampling can dominate a scientific workflow when every replicate computes a complex diagnostic from a large simulation ensemble. Parallelism is attractive because many replicate calculations can proceed independently. But changing how observation identities are shared across sampled arrays changes the statistical estimand even if the resulting confidence interval looks plausible. When paired experiments, model comparisons or repeated detector observations are analyzed on multiple workers, the resampling unit must be defined before deciding how to distribute the work.

The [SciPy 1.17.0 bootstrap reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.stats.bootstrap.html) documents the paired flag, axis, batch, statistic vectorization, interval methods, resampling result and generator controls. It distinguishes generating common resampling indices across related arrays from independently resampling each array. The [NumPy 2.3 parallel random generation documentation](https://numpy.org/doc/2.3/reference/random/parallel.html) supplies generator and stream construction strategies. The fixture below runs actual SciPy 1.17.0 and NumPy 2.3.5 locally on a six-observation synthetic experiment. It tests correctness properties, not interval coverage on a real population, distributed throughput or any particular scientific workload.

## Choose the statistical unit before its execution plan

Suppose experiment A and experiment B are evaluated on the same data seed, subject, simulation grid, or stored input realization. The scientific question may be the mean difference between their outcomes across those matched realizations, not the difference between two independently sampled groups. Define an immutable mapping from each observation ID to its paired records. Document what happens when one outcome is missing, what scientific group or block it belongs to, and whether both arrays can be assumed to share independent sampling units. Align by ID and apply the missing-data policy before positional resampling; matching lengths do not establish that two arrays are correctly paired.

A paired bootstrap draws indices into the observation population and applies the same index vector to both arrays. An independent bootstrap draws separately from the two arrays, removing their pairing. These are not interchangeable implementation strategies. In the simple fixture, every B value is exactly three above the corresponding A value, so every paired replicate of the mean difference is identically three, irrespective of which observations are drawn. Independent resampling instead combines potentially unrelated A and B values and yields a variable difference. Neither a degenerate interval nor independent sampling is necessarily wrong in a different statistical question; correctness depends on the declared design.

If observations have temporal autocorrelation, share simulation trajectories, cluster by patient or device, or include repeated measurements, treating each element as independent can be invalid even when pairing is correct. Choose an approved block, cluster, stratified or hierarchical resampling method if needed. A paired flag alone does not implement arbitrary resampling design. If the approved design differs from the standard index bootstrap, use a documented custom generator and independently validate it. Define and retain how uncertainty relates to the sample and model; a statistical interval does not automatically account for numerical discretization, measurement bias or model misspecification.

## Demonstrate pairing and draw replay

Save the following as `paired_bootstrap.py`. The first synthetic experiment has a constant paired difference. The percentile method is chosen intentionally because this is a degenerate test; BCa behavior on degenerate statistics must not be inferred from it. The fixture compares 512 paired replicates in two different batch sizes and tests the independent case for nonconstant values. The second experiment uses variable integer-valued differences and compares 128 paired replicates with means of explicit index draws from a fresh NumPy generator initialized with the same seed. This exact equality is an observed property of the installed versions and this simple arithmetic, not a general cross-version API guarantee.

```python
import numpy as np
from scipy import __version__ as scipy_version
from scipy.stats import bootstrap

a = np.array([10., 20., 35., 60., 100., 140.])
b = a + 3
def mean_delta(x, y, axis=-1):
    return np.mean(y-x, axis=axis)

def run(paired, batch):
    return bootstrap((a,b), mean_delta, paired=paired,
                     vectorized=True, method="percentile",
                     n_resamples=512, batch=batch,
                     rng=np.random.default_rng(182))
paired = run(True, 64)
unpaired = run(False, 64)
whole = run(True, 512)
print("SciPy", scipy_version, "NumPy", np.__version__)
print("paired interval:", [float(paired.confidence_interval.low),
                           float(paired.confidence_interval.high)])
print("paired distribution unique:", np.unique(paired.bootstrap_distribution).tolist())
print("unpaired nonconstant:", bool(np.ptp(unpaired.bootstrap_distribution) > 0))
print("different paired batch equal:", np.array_equal(
      paired.bootstrap_distribution, whole.bootstrap_distribution))
assert np.array_equal(paired.bootstrap_distribution, np.full(512,3.))
assert np.ptp(unpaired.bootstrap_distribution) > 0
assert np.array_equal(paired.bootstrap_distribution,
                      whole.bootstrap_distribution)

# A varying paired effect: replay explicit index draws analytically.
delta = np.array([1.,3.,2.,7.,5.,4.])
rng = np.random.default_rng(901)
indices = rng.integers(0, len(a), size=(128,len(a)))
expected = delta[indices].mean(axis=1)
res = bootstrap((a, a + delta), mean_delta, paired=True,
                vectorized=True, method="percentile",
                n_resamples=128, batch=16,
                rng=np.random.default_rng(901))
print("explicit resample oracle equal:",
      np.array_equal(res.bootstrap_distribution, expected))
whole_varying = bootstrap((a,a + delta), mean_delta, paired=True,
                          vectorized=True, method="percentile",
                          n_resamples=128, batch=128,
                          rng=np.random.default_rng(901))
print("varying distribution size:", res.bootstrap_distribution.size)
print("varying batch equal:", np.array_equal(
      res.bootstrap_distribution, whole_varying.bootstrap_distribution))
assert np.array_equal(res.bootstrap_distribution, expected)
assert np.array_equal(res.bootstrap_distribution, whole_varying.bootstrap_distribution)
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python paired_bootstrap.py
SciPy 1.17.0 NumPy 2.3.5
paired interval: [3.0, 3.0]
paired distribution unique: [3.0]
unpaired nonconstant: True
different paired batch equal: True
explicit resample oracle equal: True
varying distribution size: 128
varying batch equal: True
```

The constant difference yields the interval [3, 3]. Unpaired mode introduces variability because it can sample an A value without the matching B value. Changing batch size preserves both the constant and the varying paired distributions here; only the second comparison exercises a nonconstant sequence. The variable-effect test also checks that actual SciPy 1.17.0 generated the same resampling sequence as the independently constructed index oracle for the given NumPy generator and fixture. A stronger test for your application should use a deliberately asymmetric statistical functional and heterogeneous observations. For nontrivial floating-point functions compare accepted absolute and relative numerical tolerances and use an independently evaluated subset.

The test does not validate general percentile interval coverage. For a real scientific sample record the method, confidence level and tail alternative; interval algorithms can differ, and BCa can require jackknife information and encounter degenerate cases. Keep the point estimate, replicate distribution summary, warnings, valid replicate count and exclusions. Use a separately approved statistical analysis plan rather than selecting whichever configuration produces a narrower interval.

## Partition resampling without changing the result definition

A work unit should be one replicate, or a fixed indexed range of replicate IDs. Persist the root entropy or seed reference, generator kind, software versions, exact observation manifest, resampling unit design and deterministic mapping from replicate ID or block ID to a stream. For retries, reuse the same logical block identity and stream rather than allowing scheduler placement or order of completion to determine randomness. For independent work allocations that use NumPy Generator spawning, maintain deterministic ownership of each child stream; do not start every worker with the same default seed. If results must reproduce a defined serial index stream, design and verify an explicit draw assignment rather than assuming spawned streams automatically match a one-process generator.

Never silently replace a global statistical population with the local array partition on each worker. A paired resample may request records held in many storage partitions. Repartitioning by observation ID without arranging the necessary lookup can cause individual workers to sample only their local populations. That produces a different bootstrap distribution. A valid plan can retain each global resample ID and selected observations, route required data to the worker, or compute a mathematically appropriate distributed statistic with complete coverage. For highly nonlinear statistics, independent per-shard estimates are not in general equivalent to the global statistic. The intended global draw coverage should be tested on small known data before optimizing transfer.

If workers produce compatible replicate values for a percentile interval, reconcile all expected replicate IDs and use the combined distribution to select the interval endpoints. Averaging shard confidence interval endpoints does not in general produce the pooled distribution's quantiles. For basic or BCa intervals, maintain the point statistic and any extra required information using a compatible method; simply combining intervals from separate calls is not guaranteed correct. Establish a handling policy for invalid replicate computations. A retry producing the same ID cannot be counted twice. Excluding failed replicates without reporting the mechanism can bias the inferred interval.

## Control the memory budget and qualification

SciPy's versioned bootstrap documentation describes working memory order as proportional to batch size times sample size for vectorized resampling, and describes method-dependent default batch choices. For an assumed sample size of 10 million observations and a batch of 16, one hypothetical eight-byte index buffer alone would contain 160 million entries or 1.28 billion bytes. That modeled payload omits sampled arrays, copies, the statistic's intermediates, solver state and stored replicate results. Measure actual working-set high-water marks in the intended environment, not only the source array size or the documented asymptotic bound. Select a batch cap under the allocated memory with safety margin; do not discover the limit by forcing production processes into OOM. If a larger batch improves compute efficiency, verify that any implementation-dependent sequence or numeric change remains within the accepted reproducibility contract.

Start admission with a fixed hashed observation manifest, sorted and aligned identities, approved method and independent reference on a small known sample. Test a missing match, duplicate ID, permuted local ordering, repeated replicate block and omitted block in tiny private fixtures. Reconcile result coverage before constructing the interval. Then benchmark fixed, comparable valid replicate counts under declared worker and batch settings, recording timing including data preparation, materialization, statistic execution, merge and interval computation. Report both scientific checks and actual resource evidence. If alignment, resampling, coverage or interval method changes unexpectedly, hold the results, preserve the configuration and roll back to the last validated method. A faster uncertainty calculation that samples a different population is a different scientific experiment, not an optimization.

## Related engineering guides

- [NumPy SeedSequence ensemble replay](/writing/numpy-seedsequence-hpc-ensemble-replay/) — worker stream identity.
- [SciPy Sobol block replay ensemble acceptance](/writing/scipy-sobol-block-replay-ensemble-acceptance/) — reproducible partition coverage in a different sampling design.
- [Scikit-learn grouped scientific validation](/writing/scikit-learn-grouped-scientific-validation-hpc/) — preserve scientific group identity.
- [HPC Applications](/applications/) and [Reference Library](/library/).
