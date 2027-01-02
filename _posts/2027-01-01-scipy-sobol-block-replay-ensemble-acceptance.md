---
layout: post
title: "SciPy Sobol ensembles: preserve the sample design across worker retries"
seo_title: "SciPy Sobol Sequences: Parallel Ensemble Partition and Restart Validation"
description: "Preserve scrambled Sobol sequence index coverage across HPC worker shards, reject missing or duplicate samples, and verify the complete power-of-two quadrature design."
summary: "Validate indexed quasi-Monte Carlo ensembles independently of job completion order, then treat independent full scrambled designs as the statistical replicates."
date: "2027-01-01T17:40:10-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-sobol-block-replay-ensemble-acceptance/
tags: [SciPy, Python, Quasi-Monte Carlo, Uncertainty Quantification, Scheduling]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, schedulers, parallel-programming, benchmarking, reliability]
---

An uncertainty-quantification study may evaluate hundreds of expensive thermal, fluid or molecular models at different parameter combinations. A scheduler array can parallelize the evaluations, but blindly drawing independent pseudo-random inputs on each worker changes the scientific experiment when it was designed around a common low-discrepancy sequence. Retrying a worker from the wrong sequence position can double-count an input. Dropping failed members may also destroy the balance of the original quadrature rule.

A Sobol design couples the jobs through their logical sample indices, not through execution order. This guide targets the [SciPy 1.17.0 Sobol interface](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.stats.qmc.Sobol.html); a fixture executed locally with Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The objective is to verify a reproducible dispatch design and an analytic integral, not to claim faster convergence on a production simulation.

## Decide what one design represents

Let one design contain N = 2^m points in d dimensions. Each row is a point in the unit hypercube; each coordinate is mapped into a scientifically justified physical parameter distribution. A constant seed plus identical generator configuration produces the same scrambled design in the pinned local version. The sample points are not ordinary independent draws; they are deliberately correlated to cover the domain. Independent scrambled designs can be used as replicates for uncertainty estimates. Individual slices of one design are not independent replicate estimates.

SciPy documents that the base-two generation method maintains balance for the complete design and warns against arbitrary sample sizes, removing initial points or thinning the sequence. Scrambling does not license dropping a failed evaluation. It also documents the generator bit-depth constraint, so the design cannot be extended indefinitely beyond the configured maximum number of points. Record m, dimension, explicit bit depth, scrambling mode, generator/version, the seed and mapping version. Specify the independent replicate identity as a separate field.

The intended layout is:

```text
One scramble, design R
indices 0..63    --> worker logical block 0 --+
indices 64..127  --> worker logical block 1 --+
indices 128..191 --> worker logical block 2 --+--> verified full design R
indices 192..255 --> worker logical block 3 --+
```

A restart retrieves the same logical index range with the same design identity. An independent next scramble receives its own identity and complete index roster. Neither MPI rank nor scheduler job ID is an appropriate permanent sample identifier if resource assignment can change.

## Dispatch by logical index, not completion time

For small designs, the straightforward architecture creates the complete roster once with `random_base2(m)`, stores it with its manifest and assigns contiguous index intervals. It reduces dependence on reconstruction behavior across upgrades. Store the transformed physical input as well, because even if Sobol coordinates regenerate exactly, a changed inverse distribution implementation may alter solver parameters.

For larger designs where central transfer is undesirable, a worker may regenerate a segment from a fresh equivalent engine, fast-forwarding to the assigned offset. Use this only when pinned configuration and comparisons to full design generation have been established. A partial segment is an implementation of the larger design, not an independent balanced design of its own. In production choose contiguous, preassigned half-open logical ranges and validate that union and cardinality equal the expected full roster. If a block result arrives twice due to a retry, preserve the first accepted output or explicitly adjudicate conflicts using versioned inputs and output digests; never count both.

## Run a local finite acceptance fixture

Create an isolated scratch directory and save the program as `sobol_blocks.py`. It generates 256 points in three dimensions and reconstructs the design in deliberately shuffled 64-point blocks. For this toy integrand f(x) = x1 × x2 × x3, the integral on the unit cube is (1/2)^3 = 0.125 independently of SciPy. Two negative controls simulate a missing block and a duplicate replacing another block. The program makes no solver calls and uses no production resources.


```python
import numpy as np, scipy
from scipy.stats import qmc

m,d,seed=8,3,225
n=2**m
def engine():
    return qmc.Sobol(d=d,scramble=True,bits=30,rng=np.random.default_rng(seed))
X=engine().random_base2(m)
def worker(start,stop):
    e=engine()
    if start:
        e.fast_forward(start)
    a=e.random(stop-start)
    return np.arange(start,stop),a
blocks=[worker(a,a+64) for a in (128,0,192,64)]
def assemble(parts):
    ids=np.concatenate([p[0] for p in parts])
    if ids.size!=n or not np.array_equal(np.sort(ids),np.arange(n)):
        raise ValueError("logical index coverage failure")
    return np.concatenate([p[1] for p in parts])[np.argsort(ids)]
Y=assemble(blocks)
assert np.array_equal(X,Y)
f=lambda A: np.prod(A,axis=1)
known=0.5**d
val=f(Y).mean()
print(f"NumPy {np.__version__} | SciPy {scipy.__version__}")
print(f"design size={n}, dimension={d}, block=64, scramble seed={seed}")
print("shuffled block reconstruction bitwise identical:",np.array_equal(X,Y))
print(f"integral={val:.10f}; exact={known:.10f}; absolute error={abs(val-known):.3e}")
assert abs(val-known)<0.01
for name,broken in [("missing",blocks[:-1]),("duplicate",blocks[:-1]+[blocks[0]])]:
    try:
        assemble(broken)
    except ValueError as exc:
        print(name,"rejected:",exc)
    else:
        raise AssertionError(name)
print("PASS: complete allocation, identical replay, analytic check and corrupted rosters rejected")
```

The local execution recorded the following results.

```text
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python sobol_blocks.py
NumPy 2.3.5 | SciPy 1.17.0
design size=256, dimension=3, block=64, scramble seed=225
shuffled block reconstruction bitwise identical: True
integral=0.1254727877; exact=0.1250000000; absolute error=4.728e-04
missing rejected: logical index coverage failure
duplicate rejected: logical index coverage failure
PASS: complete allocation, identical replay, analytic check and corrupted rosters rejected
```

The all-coordinate replay comparison passes bitwise in this environment. The toy integral satisfies its deliberately broad fixed tolerance. It is not an error bound for a real integrand or a guarantee of bitwise stability across package releases. Inspect any warning from the generator about the balance or point limit; do not suppress it to make the test pass. Both corrupt rosters are detected before computing a quadrature result.

## Extend the method to a scientific solver ensemble

Before submission, preserve an input manifest with model revision, run parameters, units, transformation rules, design index, replicate identity, stage and output acceptance rules. Use the same meshing and iteration policy, or define explicitly which quantities vary. Identify whether the intended model is deterministic given its input; an internally randomized simulation requires additional seed and replicate management. The Sobol generator seed does not control an unrelated simulator RNG.

For each completed sample, validate physical feasibility and the requested response using fixed checks. A fluid case may require conservation and residual convergence; a structural case may need a force or displacement consistency check. A run that exits successfully but returns a nonphysical response is not accepted. Write metadata and response to a uniquely named staged object, validate and then promote to the immutable accepted index slot. Keep attempts separate from accepted members. If a failed case cannot be solved by rerunning the approved model, report an incomplete design and examine the scientific reason; substituting a nearby parameter point silently changes the quadrature.

Test one run with different worker counts and asynchronous ordering. Repeat with at least one intentional interruption in nonproduction scratch jobs and replay its block. Compare final accepted input hashes and outputs by logical sample, not completion order. Include duplicate detection, missing-member detection, unexpected extra indices and output validity. A mismatch in an accepted index with two outputs is an investigation, not a signal to average them indiscriminately. Archive the version-pinned generator environment alongside input manifests before any upgrade.

## Measure scaling without degrading the experiment

Track counts of accepted unique sample IDs, failures, retries and unresolved responses by replicate. Measure solver service time, elapsed completion time including queue delay, storage and dispatch overhead; isolate design-generation time if evaluating it as a bottleneck. Worker throughput measured as attempted jobs can look excellent while logical design progress is poor. Compare the same complete design when assessing different CPU counts, scheduler packing, nodes or accelerator configurations. Keep scientific convergence and physical tolerance fixed.

For a cost decision use actual queue and allocation records where available and count incomplete designs separately. A speed-up from dropping the slowest or most difficult input samples is not a scientific optimization. If increasing N, use a separately recorded power-of-two design or a rigorously validated compatible extension under the same generator configuration. To estimate uncertainty, analyze variation across independent complete scrambles; do not treat each individual point or each worker chunk as an independent observation for an ordinary standard error. Analyze the effect of transformations and the integrand's regularity, and justify replicate count and interval method separately.

## Decision and rollback

Promote a worker implementation only if it reproduces the complete versioned sample design, rejects corrupted rosters and yields scientifically accepted response data. If a newer generator, scheduling strategy or mapping alters points, preserve earlier inputs and fall back to the immutable pre-generated roster while investigating. Abort only the isolated candidate/retry jobs; leave accepted members and the previous design untouched. There is no need to rebuild global state or modify a production scheduler.

For independent pseudo-random trajectories rather than a coupled quadrature design, use the different protocol in [NumPy SeedSequence ensemble replay](/writing/numpy-seedsequence-hpc-ensemble-replay/). The [BiocParallel RNG redo acceptance guide](/writing/biocparallel-rng-redo-acceptance/) discusses logical-task recovery, while [COMSOL cluster parametric sweep](/writing/comsol-cluster-parametric-sweep/) addresses application-level dispatch planning.

## Primary reference

- [SciPy 1.17.0: Sobol](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.stats.qmc.Sobol.html) — scrambling, bit depth, generation methods, fast-forwarding and the balance warning. Accessed January 1, 2027.

Related engineering method: [SciPy logsumexp: qualify distributed likelihoods and signed reductions](/writing/scipy-logsumexp-distributed-likelihood-qualification/).
