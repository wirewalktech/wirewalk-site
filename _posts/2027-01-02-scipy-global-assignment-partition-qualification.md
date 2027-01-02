---
layout: post
title: "SciPy assignment: qualify global matching before dividing observation rows"
seo_title: "SciPy assignment: qualify global matching before dividing observation rows"
description: "Verify SciPy linear sum assignment, collision-free row partitions, dummy penalties and objective correctness in scientific tracking workloads."
summary: "A native SciPy fixture contrasts a globally feasible association with invalid greedy and row-sharded solutions and checks explicit unmatched penalties."
date: "2027-01-02T04:35:38-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-global-assignment-partition-qualification/
tags: [SciPy, Scientific Computing, Assignment, Sparse Graphs, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SciPy
app_family: scientific-computing
reference_topics: [applications, parallel-programming, benchmarking]
---

Tracking particles, associating independently detected signals, or matching simulated observations to hypothesized objects often requires a one-to-one assignment. A cost matrix expresses how compatible each observation is with each candidate. The optimization is attractive for parallel work because many matrix entries can be evaluated independently, but splitting the assignment solver by observation rows is generally not equivalent to solving the complete problem. Two shards may choose the same candidate, each for locally convincing reasons. A fast partitioned solver can thus return a physically invalid association with an apparently better cost.

The [SciPy 1.17.0 linear_sum_assignment reference](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.optimize.linear_sum_assignment.html) describes the linear sum assignment problem, square and rectangular cases, and the returned row and column indices. The small local fixture uses that exact SciPy version to execute dense, finite synthetic association examples and an explicit unmatched-observation policy. The function minimizes a mathematical objective, not the scientific truth of a tracking model. The procedure below tests feasibility and objective optimality for constructed data; it does not measure a real tracking workload or prove a physical cost model.

## Specify the physical assignment and cost contract

Let Cᵢⱼ be the cost of assigning observation i to candidate j. A square complete assignment selects exactly one entry per row and column. Each selected pair contributes its cost once. In a rectangular case, the solver need not assign every row or every column: the smaller axis limits the cardinality for an ordinary feasible rectangular matching. Decide whether this cardinality is physically meaningful before constructing the matrix. For example, a detection algorithm may allow missed particles or false positives even if the number of observations and predicted tracks is equal.

Avoid encoding a missing permissible edge as zero. It would appear to have unusually high utility in a positive minimization objective. If the scientific model has gating, define the prohibited association precisely and choose a representation supported by the deployed version and solver. The dense fixture below uses positive infinity to forbid certain cross-dummy edges; it establishes behavior only for those feasible inputs in the executed version. A fully blocked observation or infeasible mandatory matching requires an explicit handling policy. Do not silently relax the gate or treat the exception as a valid empty result.

If an observation may remain unmatched, define the cost of that outcome using the scientific significance of a missed detection, rather than tuning it to obtain the desired match count after seeing solver results. One explicit model adds private dummy columns, each accessible to its associated observation at the specified penalty. If unmatched candidates also incur a cost, implement that distinct objective using a fully specified construction; the one-sided dummy model shown here does not represent it. Keep dimension, scaling and penalty conventions in the acceptance record.

## Execute known collision and unmatched cases

Save as scipy_assignment_fixture.py. Three observations have deliberately different costs. The first two both prefer the same candidate, and a third prefers a candidate that is needed by a different observation in the global solution. The fixture evaluates the global SciPy result, independent greedy row choices and genuinely separate row shards. It enumerates the feasible tiny assignments to establish an independent objective oracle, and then tests private dummy columns in a feasible rectangular augmented matrix.

```python
from itertools import permutations
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment

# Synthetic costs for three observations and three predicted tracks.
C = np.array([[1, 2, 50],
              [1, 50, 50],
              [50, 1, 3]])
rows, cols = linear_sum_assignment(C)
total = int(C[rows,cols].sum())
oracle = min(sum(C[i,j] for i,j in enumerate(p))
             for p in permutations(range(3)))
assert total == oracle
greedy = int(C[np.arange(3), C.argmin(axis=1)].sum())
assert len(set(C.argmin(axis=1))) < 3
# Independent shards of rows still compete for the same columns.
shards = [np.array([0,1]),np.array([2])]
chosen = [linear_sum_assignment(C[i])[1] for i in shards]
assert len(set(np.concatenate(chosen))) < 3
# Explicit unmatched option per observation; only its own dummy is legal.
D = np.full((3,3), np.inf)
np.fill_diagonal(D, 2.5)
E = np.hstack([C,D])
r,c = linear_sum_assignment(E)
unmatched = r[c>=C.shape[1]]
expected = min(sum(E[i,j] for i,j in enumerate(p))
               for p in permutations(range(6),3))
assert E[r,c].sum() == expected and np.isfinite(E[r,c]).all()
print("NumPy",np.__version__,"SciPy",scipy.__version__)
print(f"global columns={cols.tolist()}; total={total}; greedy={greedy} invalid")
print("independent shards:",[a.tolist() for a in chosen],"duplicate tracks")
print(f"dummy-aware cost={E[r,c].sum():.1f}; unmatched rows={unmatched.tolist()}")
print("global and dummy-aware exhaustive oracles agree: PASS")
```

```console
$ python scipy_assignment_fixture.py
NumPy 2.3.5 SciPy 1.17.0
global columns=[1, 0, 2]; total=6; greedy=3 invalid
independent shards: [[1, 0], [1]] duplicate tracks
dummy-aware cost=4.5; unmatched rows=[0]
global and dummy-aware exhaustive oracles agree: PASS
```

The transcript is from the local native SciPy run. The greedy score of 3 is lower than the constrained global score of 6 only because the greedy solution is invalid. The row-sharded solutions also collide. The best dummy-aware score differs because the construction changes the feasible set and objective: 4.5 is not a performance improvement over 6. The unmatched row is a defined outcome, not a candidate that somehow vanished during parallel processing. The exhaustive enumeration only scales to tiny cases and is included as a correctness oracle, not a production algorithm.

## Prove whether the problem can be decomposed

Parallelize pair-cost construction first if that stage is expensive. Each worker should return values with explicit observation and candidate identities and consistent cost units. An identical matrix can be reconstructed from differently spaced row or column shards. Reject duplicate or missing required entries by identifier, and distinguish physically prohibited pairs from entries missing because a worker failed. Retain source and model version with the matrix manifest.

A mathematically valid independent solver decomposition is possible when the admissible pair graph actually separates into disconnected components and the complete objective has no constraints coupling them. Construct a bipartite graph whose vertices are observations and candidates and whose edges are admissible pairs. Connected components may each be solved under the corresponding feasibility and unmatched policy. Verify that no admissible edge crosses a component boundary, and that global cardinality and penalties are represented correctly by the component objectives. A global maximum count or shared quota may couple components even when the edges do not. Track candidates not incident to any observation if unused-candidate penalties exist. Merely placing adjacent rows on the same worker does not establish independence.

If pruning expensive edges is desirable for memory or runtime, validate it as a modeling approximation, not a transparent optimization. A candidate edge that ranks poorly within a row may be necessary when several observations compete with one another. Compare a pruned policy with the original dense problem on representative smaller cases; capture missing feasible solutions, changed objective and changed scientific association outcomes. Candidate graph degree distributions and component sizes can help predict whether this route is worthwhile, but do not prove equivalence.

The dense input alone requires approximately 8mn bytes for m by n float64 entries; temporary arrays, copies, the solver and output add memory beyond that lower bound. Measure actual peak resident memory on the target version and data rather than relying on this input-size arithmetic as a sizing guarantee. For large sparse admissible graphs, consider the separately documented sparse matching interface only after qualifying its edge and zero-weight representation, feasibility conditions, and semantics against the dense reference.

## Qualify target workloads and benchmark useful matches

Use approved small synthetic or experimentally identified observations with known association constraints and labels. Record observation IDs, candidate IDs, cost-generation code and version, expected gating, dtype and penalty choices. Include cases with asymmetric axis sizes, ties and exact symmetry, unmatched items, deliberately forbidden edges and a separate infeasible case to test the refusal policy. Independently verify index bounds, uniqueness of selected rows and columns, allowed-edge membership, and the count and identity of explicit unmatched outcomes. Recompute the objective directly from the immutable original matrix, including the appropriate penalties.

For tied optimum solutions, requiring one particular order of equivalent candidate IDs may be an overly strict numerical acceptance criterion. Compare cost and feasibility first and then apply any physics-based tie policy that was predeclared. Do not add an arbitrary floating-point perturbation after a run simply to make labels stable. Keep the index-to-ID mapping for both axes as separate checked metadata; a stale matrix column order can pass a cost check performed against the same incorrectly labeled matrix.

On an isolated approved local machine or test allocation, benchmark cost construction, matrix assembly or graph partitioning, solve and final verification separately. Record dimensions, admissible edge counts, component size distribution, numerical representation, library versions, process count, memory and elapsed time for the complete accepted association. The executed fixture here did not record performance metrics. Use a fixed physical dataset across comparisons and measure useful accepted matches, not raw row processing rate from independent conflicting solvers. Roll back to the validated complete solver or refuse the affected association if a partition's equivalence conditions fail. Preserve all original data and record the rejected partition map.

Related coverage includes [SciPy periodic neighbor search](/writing/scipy-kdtree-periodic-neighbor-search-qualification/) and [sparse shortest-path edge qualification](/writing/scipy-sparse-shortest-path-edge-qualification/). The recurring architectural lesson is that expressing independent cost computations in parallel does not make their coupled mathematical solution independent.
