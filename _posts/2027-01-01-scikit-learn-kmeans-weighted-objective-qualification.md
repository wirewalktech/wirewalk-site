---
layout: post
title: "Scikit-learn K-means: qualify weighted objectives and cluster identity"
seo_title: "Scikit-learn K-means HPC: Weighted Objective and Cluster Validation"
description: Verify sample weights, objective consistency, label permutations and sufficient statistics before scaling scientific K-means clustering.
summary: A native weighted K-means fixture independently reconciles cluster means and inertia, validates replication and weight scaling, and catches label-permutation comparisons.
date: "2027-01-01T23:31:36-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scikit-learn-kmeans-weighted-objective-qualification/
tags:
- scikit-learn
- K-means
- Clustering
- Scientific Machine Learning
- Benchmarking
content_type: How-to
domain: HPC application performance
application: scikit-learn
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

K-means is routinely applied to feature vectors from simulations, scientific instruments, molecular conformations, raster observations and high-throughput measurements. A data pipeline often combines observations representing unequal quantities: a mesh cell may stand for a different physical volume, a representative record may represent many identical observations, or a survey may provide weights that encode sampling frequencies. Treating these as unweighted rows changes the optimization objective, even if training completes faster and assigns every record a cluster. Equally, comparing numerical cluster labels across independent fits without resolving their permutation can wrongly reject a mathematically equivalent solution.

The scikit-learn 1.8 [KMeans reference](https://scikit-learn.org/1.8/modules/generated/sklearn.cluster.KMeans.html) documents sample weights, inertia, initialization, algorithm choices and convergence considerations; the [adjusted Rand score reference](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.adjusted_rand_score.html) describes a clustering-partition comparison insensitive to label permutations. The bounded fixture below ran scikit-learn 1.8.0 locally with a fixed initial center array. It is a correctness gate, not a performance comparison, a field segmentation result or a claim about global optimality.

## Specify the actual optimization target

For feature vector x[i], nonnegative weight w[i] and assigned center c[z[i]], the usual weighted Euclidean K-means objective is the sum of w[i] times squared Euclidean distance from x[i] to its assigned center. For fixed assignments and positive total weight of cluster j, the optimal center is the sum of w[i] times x[i] divided by the sum of w[i] for points assigned to j. Model the feature transformations and the weight definitions together. A change in the feature scale changes which coordinates dominate the distance. A weight cannot generally repair a changed coordinate system, missing scientific features or incorrectly assigned physical units.

Record the exact quantities that the weights encode: multiplicity, cell volume, inclusion-probability adjustment or another explicitly justified measure. Nonnegative frequency weights are an especially transparent test case because an integer weight can be interpreted as replicating that row, subject to initialization and numerical behavior. That is not permission to treat fractional or survey weights as repeated independent observations for uncertainty analysis. Reject invalid, nonfinite or prohibited weights before fitting; require a positive total on any cluster used for a mean. Empty clusters or zero-mass assignments need an explicit initialization/reallocation policy in the chosen implementation and a separate reference case. Do not silently invent a center with no supporting observations.

For comparative acceptance, freeze the population and feature columns, input ordering, weight vector, dtype, initialization policy, restart configuration, stopping tolerance, iteration cap and chosen algorithm. The initial center policy determines the local solution reached by a nonconvex clustering algorithm. The documented meaning of automatic restart counts varies with initialization settings, so an explicit `n_init` and fixed centers are useful for an admission fixture. This is not a recommendation that one initialization is sufficient for a scientific campaign. Later evaluate multiple independent permitted seeds/restarts, record their objectives and establish solution stability. Do not compare one candidate with many tries against another with one try and attribute all quality differences to hardware.

## Run a weighted fixed-center fixture

Save `sklearn_kmeans.py`. Four scalar positions 0,2,10,12 have weights 3,1,1,3, and the initial centers are 0 and 12. In the selected solution the weighted means are 0.5 and 11.5, each with total mass four. At these centers the total objective is six. The fixture also fits an explicitly replicated dataset with the same fixed initial centers, doubles all sample weights and compares an unweighted fit under the *original* weighted objective. This last distinction matters: comparing each fit's native inertia with different objective definitions would be meaningless.

```python
import numpy as np
import sklearn
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
x=np.array([0.,2.,10.,12.]).reshape(-1,1)
w=np.array([3,1,1,3])
init=np.array([0.,12.]).reshape(-1,1)
def fit(x,weight=None):
    return KMeans(n_clusters=2,init=init,n_init=1,algorithm="lloyd",
                  random_state=7,tol=1e-8,max_iter=100).fit(x,sample_weight=weight)
m=fit(x,w)
r=fit(np.repeat(x,w,axis=0))
u=fit(x)
labels=m.predict(x)
mass=np.bincount(labels,weights=w,minlength=2)
moment=np.bincount(labels,weights=x[:,0]*w,minlength=2)
oracle=moment/mass
scaled=fit(x,2*w)
recomputed=np.sum(w*(x[:,0]-m.cluster_centers_[labels,0])**2)
wrong=np.sum(w*(x[:,0]-u.cluster_centers_[u.predict(x),0])**2)
print("scikit-learn",sklearn.__version__)
print("mass:",mass.tolist(),"centers:",m.cluster_centers_.ravel().tolist())
print("weighted objective:",m.inertia_,"manual:",recomputed,"unweighted-fit objective:",wrong)
print("replication objective:",r.inertia_,"doubled weights objective:",scaled.inertia_)
print("raw-label agreement after known permutation:",float(np.mean(labels==1-labels)),
      "ARI:",adjusted_rand_score(labels,1-labels))
assert np.allclose(m.cluster_centers_.ravel(),oracle)
assert np.allclose(m.cluster_centers_,r.cluster_centers_)
assert np.allclose(m.cluster_centers_,scaled.cluster_centers_)
assert np.isclose(m.inertia_,6) and np.isclose(recomputed,6)
assert np.isclose(r.inertia_,6) and np.isclose(scaled.inertia_,12)
assert np.isclose(wrong,8) and adjusted_rand_score(labels,1-labels)==1
```

Actual local execution January 1, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python sklearn_kmeans.py
scikit-learn 1.8.0
mass: [4.0, 4.0] centers: [0.5, 11.5]
weighted objective: 6.0 manual: 6.0 unweighted-fit objective: 8.0
replication objective: 6.0 doubled weights objective: 12.0
raw-label agreement after known permutation: 0.0 ARI: 1.0
```

The unweighted fit produces a weighted objective of eight when evaluated independently with the original weights. In this synthetic problem, duplication and weighted fitting agree, and doubling all weights doubles inertia without moving the centers. This scaling property is a useful metamorphic test: a candidate that divides the objective by total mass before reporting it may produce a differently normalized metric rather than an algorithmic regression. Clearly name the measured denominator, then reconcile it with the intended sum. These exact simple values are specific to the fixture.

The code also permutes both known cluster labels and shows that direct numerical label agreement is zero while adjusted Rand score is one. Adjusted Rand score checks agreement of partitions, not centroid coordinates or weighted scientific objective. It is unweighted by sample mass in this API. Use it as one diagnostic, alongside weighted objective, cluster mass, centroid alignment and feature-specific acceptance. For a fit with a different center ordering, establish a correspondence from centers or a domain-approved assignment mapping; if correspondence is ambiguous because centers overlap, report it rather than suppressing the discrepancy. Preserve cluster identity explicitly for downstream systems where labels are persistent domain identifiers.

## Define the distributed or streamed step

The verified fixture is an in-process scikit-learn fit. Launching several independent fits on separate HPC ranks and then averaging their centers is not equivalent to fitting one global weighted population. Local labels have arbitrary permutations and local solutions can choose different partitions. Even if all workers agree on the current center order and assignments, averaging their means without using their cluster masses is wrong for unequal partition weights.

For a candidate synchronous Lloyd-style iteration, distribute the same versioned center array to all workers. Every worker assigns its disjoint owned observations relative to those centers, accumulates mass and weighted feature sums per center, and records local weighted objective and row coverage. Combine these sufficient statistics by consistent center index and calculate new centers only for those with positive accepted global mass. Verify reduction dtype, mean reconstruction, objective and coverage before broadcasting the next iteration. The aggregate objective must refer to a declared center generation; after updating centers, recompute the final objective on the candidate final assignments. A retry must replace its previous partial statistics, not add another copy.

This describes a testable mathematical iteration, not a claim that scikit-learn KMeans implements that distributed architecture. If a separate service or package is proposed for multi-node training, confirm its own contract, messaging model, supported feature/weight representation and convergence behavior, then run a full end-to-end test. A streaming or mini-batch estimator is a different optimization procedure with batch ordering and approximation controls. It may not reproduce full-batch centers exactly; define a scientifically justified fit-quality envelope and compare time to that gate rather than comparing iteration counts alone.

Resource sizing must include n observations, d features, k centers, dtype, transformed data, assigned labels, distance workspace and library-specific temporary buffers. As a hypothetical arithmetic budget, ten million rows with 128 float32 features have 5.12 GB raw feature payload (decimal), before any conversion or copy. The 64 by 128 float32 center array is only 32,768 bytes, but local distance calculation and clustering implementation can create additional workspace. The documented Elkan algorithm can allocate an additional n-by-k array; at the same n and k=64 that is 640 million entries, so measure actual element size and memory rather than assuming it is negligible. Neither modeled buffer count is measured memory consumption of this local fixture.

## Acceptance on realistic workload shapes

Select a private calibration dataset that covers disparate mass, feature scaling, near-tie assignments, empty input partitions, repeated points and a small number of extreme observations. Develop an independent weighted objective and means check in higher precision for a stable subset. Record immutable row and feature IDs plus the weighting manifest. Use two distinct test modes: a fixed-center assignment/mean test that isolates the objective and a fit-stability test over the approved restart policy. Ensure feature scaling fitted on training data is applied identically, including missing-value handling. If there are holdout or temporally separated datasets, evaluate the downstream scientific task there rather than treating cluster inertia alone as evidence of generalization.

Profile elapsed time including input decoding, feature preparation, initialization, all restarts and accepted output serialization; measure peak memory and thread topology. Use deliberate thread placement and bounded concurrency to avoid nested runtime oversubscription. Isolate accidental input copies, distance-workspace growth and population duplication during profiling. Report objective and domain fit-quality measures at the final center generation, time per accepted population fit, iterations/restarts and memory maximum. If scientific weights encode exposures, report their total separately from raw row count. An improved rows-per-second metric does not justify accepting a different weighted population.

Rollback to the last accepted initialization/weight/feature contract if the independent objective or coverage gate fails. If the candidate only changes an algorithmic approximation or restart count, require the explicitly approved fit-quality envelope on the same data, not a retrospective relaxed threshold. Preserve evidence privately without exporting original restricted observations. The accepted clustering artifact includes the center generation, mapping, scaling, weight and decision manifests.

## Related engineering guides

- [Scientific grouped validation in scikit-learn](/writing/scikit-learn-grouped-scientific-validation-hpc/) — avoid leakage across grouped observations.
- [Incremental weighted standardization](/writing/scikit-learn-incremental-standardization-weighted-validation/) — preserve feature moments and weighted scaling.
- [NumPy weighted histogram qualification](/writing/numpy-weighted-histogram-shard-edge-qualification/) — additive sufficient statistics and ownership.
- [HPC Applications](/applications/) and [Reference Library](/library/) — scientific computation resources.
