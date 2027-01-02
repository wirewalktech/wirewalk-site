---
layout: post
title: "Scikit-learn: validate exact neighbor reduction across pairwise row chunks"
seo_title: "Scikit-learn Pairwise Distance Chunking: Neighbor Identity and Memory Tests"
description: "Qualify bounded exact nearest-neighbor reductions for scientific feature ensembles with global query IDs, duplicate handling, stable ties and memory accounting."
summary: "A native scikit-learn test validates the global start-row contract against a direct-distance oracle, including duplicate features and equal-distance neighbors."
date: "2027-01-02T02:33:32-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scikit-learn-pairwise-row-chunk-neighbor-qualification/
tags: [scikit-learn, Scientific ML, Nearest Neighbors, Memory, Benchmarking]
content_type: How-to
domain: HPC application performance
application: scikit-learn
app_family: scientific-computing
reference_topics: [applications, benchmarking, parallel-programming, hardware]
---

Scientific data analysis often compares high-dimensional descriptors of simulation states, experimental samples, atomic environments or candidate parameter settings. An exact all-pairs distance matrix can occupy more memory than the input feature table and may not even be required: the downstream observable could use only the closest eligible reference for each sample. It is possible to compute distance rows in bounded chunks and immediately reduce each row to a stable neighbor choice. The important distinction is between changing memory allocation geometry and changing the scientific criteria. A chunk-local diagonal mask, deleting every zero distance, or treating row ordering as an identity tie-breaker can change a graph or selection result even if the input and metric remain unchanged.

The [scikit-learn 1.8 pairwise_distances_chunked API](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.pairwise_distances_chunked.html) documents generation of contiguous row slices and a reduction callback receiving the global starting row for each slice. The [Euclidean distance API](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.pairwise.euclidean_distances.html) describes the dot-product computation and notes possible loss of accuracy from cancellation. The following native scikit-learn 1.8.0 fixture considers finite dense features, exact nonself one-neighbor search within the same small dataset, Euclidean distance and a stable tie-break using immutable observation IDs. It is not an approximate nearest-neighbor comparison, an assertion of bitwise cross-platform equality, or a speed measurement.

## Freeze the neighbor and feature contracts

First specify what constitutes an eligible reference. If every sample in an ensemble is compared against that same ensemble, decide whether its own representation is excluded. For a separate query and reference cohort, a diagonal position has no inherent meaning. Some distinct scientifically valid observations have identical feature vectors; exclude one observation's own immutable identity, not all zero distances. Other policies may explicitly exclude members of the same trajectory, the same subject, or a near time window to prevent leakage, but these are scientific rules and not implied by Euclidean distance. Their metadata must remain adjacent to the reference indexing throughout processing.

Record the feature generation and schema, scaling or standardization parameters, missing values and outlier policy, unit conversions, metric and exact tie definition. Even with stable identifiers, a near tie in floating point can be ill-conditioned. If two distances are exactly equal under this test, choose the smaller immutable ID. For realistic noninteger inputs, define and validate a tolerance and deterministic rule for near ties appropriate to the analysis; a near-tie grouping policy can change the selection, so document it as part of the scientific contract. Ensure that each reference ID is unique, or define a richer identity key. Keep query and reference order manifests rather than relying on file listing order.

The row-chunk callback receives a distance matrix of shape (rows_in_chunk, number_of_reference_rows) and the position of its first query in the complete call. For the same dataset, row i within a chunk beginning at s corresponds to query s+i, and its own distance is at column s+i. Setting column i instead will mask a potentially valid reference in all noninitial chunks. Retain the global query IDs alongside results. With external MPI or scheduler query partitions, the call-local starting row still needs mapping through the outer query manifest; the callback start is not a universal cluster-wide row ID.

## Native neighbor selection test

Save as chunk_neighbors.py. Eight small coordinate pairs include distinct IDs with identical coordinates and equal-distance alternatives. The intentionally small temporary-distance working-memory target yields more than one row slice in the local run. The selection masks only the corresponding self column, ranks by distance then immutable reference ID and returns one ID per query. An independent squared-coordinate-difference oracle checks the result. Squared distances preserve ordering for these finite, nonnegative exact fixture values, and the oracle does not rely on the estimator's pairwise matrix.

```python
import numpy as np, sklearn
from sklearn.metrics import pairwise_distances_chunked
X=np.array([[0,0],[0,0],[1,0],[-1,0],[2,0],
            [3,1],[3,-1],[4,0]],dtype=float)
ids=np.array([105,100,107,101,102,110,109,108])
visits=[]
def reduce(D,start):
    results=[]
    visits.append((start,D.shape[0]))
    for i,row in enumerate(D):
        r=row.copy()
        r[start+i]=np.inf
        order=np.lexsort((ids,r))
        results.append(int(ids[order[0]]))
    return np.array(results)
got=np.concatenate(list(pairwise_distances_chunked(
    X,reduce_func=reduce,metric='euclidean',n_jobs=1,
    working_memory=0.00013)))
truth=[]
for i,x in enumerate(X):
    sq=np.sum((X-x)**2,axis=1)
    j=min((j for j in range(len(X)) if j!=i),
          key=lambda j:(sq[j],ids[j]))
    truth.append(int(ids[j]))
assert got.tolist()==truth
assert got[0]==100 and got[1]==105
assert all(a!=b for a,b in zip(ids,got))
assert len(visits)>1
print('scikit-learn',sklearn.__version__)
print('chunk (global start, row count):',visits)
print('query IDs:',ids.tolist())
print('selected neighbor IDs:',got.tolist())
print('PASS: direct-difference oracle, duplicate rows, stable ties, self exclusion')
```

Actual local execution January 2, 2027 (ET):
```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python chunk_neighbors.py
scikit-learn 1.8.0
chunk (global start, row count): [(0, 2), (2, 2), (4, 2), (6, 2)]
query IDs: [105, 100, 107, 101, 102, 110, 109, 108]
selected neighbor IDs: [100, 105, 100, 100, 107, 102, 102, 109]
PASS: direct-difference oracle, duplicate rows, stable ties, self exclusion
```

The duplicate coordinate at IDs 105 and 100 is intentionally allowed, so each selects the other in the tested one-neighbor rule. The later chunks select IDs other than their own. Query 108 at coordinate (4,0) has two equally distant candidates, 110 and 109; ID 109 wins the specified tie. A different ordering of the input table alone should not change the graph if immutable IDs and all other semantics are preserved. This is an observable correctness test for neighbor identity, not a benchmark of a search kernel. A dataset with no eligible neighbor for one query must emit an explicit missing-neighbor state or be rejected under the application contract. The code assumes at least two unique observations and finite coordinates; its masking logic by itself does not handle an all-ineligible row.

## Exercise the nontrivial cases before increasing scale

Make independent test cases containing distinct duplicates, repeated feature coordinates with different IDs, exact ties, near ties, missing/invalid rows and a query with no admissible reference. Reorder the reference rows and query rows while retaining ID maps, vary chunk sizes so the boundaries move, and check row ID coverage after aggregation and retries. If using a k-neighbor list, choose k only after eligibility filtering and verify the complete ordered list, including the boundary between kth and (k+1)th candidates. When using a more efficient selection routine such as partial sorting, the tie rule must include any relevant candidate excluded by the partial sort; a final sort over an arbitrary truncated subset cannot recover missing equal-distance candidates.

For numerical validation, compare direct coordinate differences accumulated at a sufficiently high precision against the faster distance API on representative data, especially vectors with very large common offsets and small physically significant differences. SciPy or NumPy explicit differences can be a small reference; avoid allocating the full three-dimensional pair-difference tensor for a large workload. The dot-product Euclidean formulation can lose significance through cancellation, as the official API notes. Evaluate errors in distance and chosen identities, not simply the sorted distance distribution. For a downstream similarity graph, confirm degree, graph connectivity or domain-specific graph statistics in addition to sampled pair identities. A coarser feature type, reduced precision or changed feature scaling that alters admitted neighbors is a distinct method and must not be passed off as the same faster calculation.

## Plan distance payload and actual worker memory separately

For n query rows and m reference rows, a dense temporary float64 matrix has modeled payload 8nm bytes. For B rows per chunk, that payload becomes 8Bm bytes, while the full reference feature table, norm vectors, metric implementation workspaces, sorting buffers and application state still consume memory. If m is 100,000, one dense float64 distance row alone represents 800,000 logical bytes. The requested scikit-learn working-memory parameter is a target for temporary distance chunks, not a hard resident-memory limit or a distributed scheduler allocation. At least one row may be required even when that row exceeds the target.

Do not materialize all distance chunks in a list; consume the reduction results as produced. The small code concatenates reduced IDs only. Its full sort is simple and deterministic but not necessarily the preferred large-scale routine; test an exact top-k selection with a stable tie amendment against this reference before adopting it. If the reference cohort cannot fit on a worker, independently validate reference-column partitioning and merge eligible local top-k results under the same tie rule. Merely splitting query rows leaves every worker requiring a reference view. Concurrent processes may replicate it or share read-only backing pages in different ways; take actual process and allocation memory measurements.

Use approved compute, immutable features, bounded scratch files and a controlled one-worker/one-thread reference first. Compare working-memory settings with the exact same query and reference order, eligibility and feature dtype. Record accepted queries per second including all reductions, peak allocation memory, startup and reference retrieval cost, chunk count and task tail latency. Do not combine a memory change with a metric approximation in the same benchmark. Stop on correctness regression or scheduler memory pressure; coordinate BLAS and job-level thread counts to avoid oversubscription.

## Admission and rollback

Publish outputs into a new run generation with input and reference generation IDs, query keys, selected reference IDs, metric and tie policy. Require each query once and validate representative exact comparisons before promotion; discard duplicate successful retries using immutable query keys. Preserve the original feature table, previous accepted neighbor graph and method manifest so a failed memory, numerical or scientific check can revert to the earlier exact profile. Never change the reference cohort merely to make the new system fit without design approval.

## Related engineering guides

- [SciPy KD-tree periodic neighbor qualification](/writing/scipy-kdtree-periodic-neighbor-search-qualification/) — a distinct neighbor model for periodic geometry.
- [Scikit-learn grouped scientific validation](/writing/scikit-learn-grouped-scientific-validation-hpc/) — evaluation cohort and leakage boundaries.
- [Scikit-learn K-means weighted objective qualification](/writing/scikit-learn-kmeans-weighted-objective-qualification/) — downstream numerical invariants.
- [HPC Applications](/applications/) and [Reference Library](/library/).
