---
layout: post
title: "SciPy KD-tree: qualify periodic radius searches before parallel analysis"
seo_title: "SciPy KD-Tree Periodic Radius Search and Worker Scaling"
description: "Verify periodic neighbor identities, exact radius semantics and count-only queries before sizing KD-tree workers for large scientific point datasets."
summary: "Use a minimum-image reference to separate valid neighborhood throughput from faster but scientifically different approximate or nonperiodic searches."
date: "2027-01-01T11:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-kdtree-periodic-neighbor-search-qualification/
tags: [SciPy, Python, KD-Tree, Molecular Dynamics, CPU, Parallelism]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
---

Radius queries underpin coordination-number statistics, particle-neighborhood analysis, point-cloud preprocessing and candidate interaction searches. A faster tree build or query is not useful when an index loses contributions across the periodic seam, silently changes distance metrics, or treats two particles at identical positions as one. An HPC capacity test should establish *which neighbors* were returned before comparing threaded query performance.

Use SciPy 1.17.0's [cKDTree constructor](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.spatial.cKDTree.html) and [query_ball_point](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.spatial.cKDTree.query_ball_point.html) documentation, checked January 1, 2027. The two tree class names have been functionally equivalent since SciPy 1.6; the older spelling remains useful for compatibility. The bounded fixture below ran locally with Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. Neither large-cluster throughput nor physical simulation performance was measured.

## Fix the spatial contract

For positions wrapped onto an orthogonal periodic box, a per-axis displacement may be reduced to its minimum image. For a unit square, an x-coordinate difference of 0.875 is only 0.125 through the periodic seam. Pass the box dimensions in the same length unit as the coordinates. The tree's periodic box option requires indexed input positions in the half-open interval from zero to the corresponding box dimension. A skewed triclinic lattice is **not** represented by three independent orthogonal box lengths. Use a validated minimum-image algorithm for the actual cell geometry instead.

Select a norm and radius from the analysis specification, not from the fastest benchmark. The default Euclidean norm is appropriate for many geometric neighbor queries; other Minkowski norms define different neighborhoods. Keep exact searching at `eps=0` as the baseline; nonzero epsilon changes branch pruning and acceptance boundaries, so a faster approximate search can omit or add IDs relative to exact radius membership. A count-only output also cannot substitute for an edge list when downstream observables use atom identities or pair distances.

The indexed array must remain unchanged while querying the tree. The constructor may retain a view of contiguous double-precision data. Either make ownership explicit or use a copy for correctness at the cost of additional memory. Rebuild the tree for a changed simulation frame rather than mutating the indexed coordinates in place.

## Run a periodic-neighbor acceptance fixture

This six-point configuration includes two identical coordinates with distinct IDs, a periodic seam pair, an inclusive distance boundary, and isolated particles. Binary-representable coordinates avoid ambiguity from decimal rounding at the exact threshold. The independent dense pair-distance calculation is intentionally small.

Save and execute this Python script in the intended environment:

```python
import numpy as np
from scipy.spatial import cKDTree
points = np.array([[.0625,.5],[.9375,.5],[.25,.5],[.5,.5],[.5,.75],[.0625,.5]])
r = .1875
tree = cKDTree(points, boxsize=1., copy_data=True)
d = np.abs(points[:,None,:] - points[None,:,:])
d = np.minimum(d, 1-d)
ref = np.sum(d*d, axis=2) <= r*r
expected = [np.flatnonzero(row).tolist() for row in ref]
a = tree.query_ball_point(points, r, workers=1, eps=0., return_sorted=True)
b = tree.query_ball_point(points, r, workers=2, eps=0., return_sorted=True)
counts = tree.query_ball_point(points, r, workers=2, eps=0., return_length=True)
assert a.tolist() == b.tolist() == expected
np.testing.assert_array_equal(counts, ref.sum(axis=1))
assert np.all(np.diag(ref))
assert 1 in expected[0] and 5 in expected[0]
print("periodic exact neighbor IDs:", expected)
print("query counts:", counts.tolist(), "PASS")
```

Executed locally January 1, 2027:

```text
periodic exact neighbor IDs: [[0, 1, 2, 5], [0, 1, 5], [0, 2, 5], [3], [4], [0, 1, 2, 5]]
query counts: [4, 3, 3, 1, 1, 4] PASS
```

These counts include the query particle itself. For a coordination number excluding self, remove the exact self ID, not every zero-length separation; duplicated positions with other IDs remain eligible. For a unique undirected relation, enforce a canonical pair ordering and compare sorted pairs rather than summing both directed neighbor lists. With measured floating-point coordinates, predefine a boundary policy and evaluate near-cutoff sensitivity rather than pretending every implementation makes identical choices at an ill-conditioned threshold.

## Size the real query

The fixture proves six-point radius semantics and equivalence at two worker settings. It does not test a production radius distribution, data motion, or parallel speed. On a reserved test node, choose frames with both sparse and dense regions and repeat the following matrix using the same coordinates and query centers:

| Factor | Candidate settings | What stays fixed |
| --- | --- | --- |
| Leaf size | 8, 16, 32, 64 | Coordinates, radius, exact mode |
| Worker count | 1, 2, 4, then allocated CPUs | Tree, query count, output type |
| Output | IDs versus lengths | Compare only identical scientific work |
| Query order | Existing order versus region-grouped | Restore original query IDs |
| Frame reuse | One query per frame versus many | Same frame geometry, no stale index |

The query method exposes a worker count; one is the documented default. Do not use all processors on a login node or in a job that has a smaller scheduler CPU allocation. Record affinity and the scheduler's task CPU budget before setting the worker count. If each MPI process analyzes a different frame, divide total rank activity and per-rank worker count across the node. Allocating every rank all cores can create oversubscription. Report build time, query time, output conversion/write time and peak process memory separately. Record radius distribution, mean and high-percentile neighbor count, number of query points and cell dimensions. A dense query can produce many legitimate relations, and the output allocation may dominate tree work.

Chunk query centers by index to limit output memory when the downstream computation permits it. Retain a mapping from each chunk back to global particle IDs; a chunk should only restrict queries, not truncate candidate neighbors across the domain boundary. Distributing the index across nodes is a different method and needs appropriate halo exchange or complete index replication. For periodic box dimensions and finite radius, verify boundary exchanges at both physical and rank seams against the exact single-process subset.

## Decision and rollback

Admit additional workers only when the exact neighborhood contract continues to pass and the end-to-end analysis rate improves within the job's memory allotment. Compare counts and selected exact neighbor ID sets on a representative subset, and validate derived observables (e.g., coordination distribution) along with query latency. For approximate mode, specify scientific error limits and test both false discoveries and missed neighbors; never relabel approximate results as exact. If output memory dominates, lower query batch size or use counts where IDs are genuinely unnecessary. If worker scaling plateaus, preserve the lower-resource valid setting and compare independent ensemble parallelism rather than requesting additional CPUs without useful throughput.

Related: [LAMMPS neighbor-list validity and rebuild cadence](/writing/lammps-neighbor-list-skin-rebuild-qualification/), [Python ensemble worker memory mapping](/writing/joblib-memmap-scientific-ensemble-workers/), and the [HPC scientific programming collection](/applications/scientific-computing/).

Related engineering method: [Scikit-learn: validate exact neighbor reduction across pairwise row chunks](/writing/scikit-learn-pairwise-row-chunk-neighbor-qualification/).

Related engineering method: [SciPy assignment: qualify global matching before dividing observation rows](/writing/scipy-global-assignment-partition-qualification/).
