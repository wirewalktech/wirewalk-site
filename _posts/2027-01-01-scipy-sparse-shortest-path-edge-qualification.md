---
layout: post
title: "SciPy sparse shortest paths: preserve zero edges, direction and vertex identity"
seo_title: "SciPy Sparse Graph Shortest Paths: Directed Edges and Zero Weights"
description: Qualify sparse graph representation, directed paths, predecessor identity and partitions before optimizing large scientific network distance computations.
summary: A native sparse graph probe shows how removing an explicit zero, converting to dense, dropping a vertex or coalescing parallel observations changes the scientific graph.
date: "2027-01-01T23:31:36-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/scipy-sparse-shortest-path-edge-qualification/
tags:
- SciPy
- Scientific Graphs
- Sparse Matrices
- Data Partition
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

Shortest paths are used to quantify travel through simulated networks, molecular interaction graphs, transportation models and sparse geometric connectivity. For a sparse graph built from billions of physical relationships, performance engineering starts with an input representation contract. An apparently harmless operation such as dropping explicit zeros can turn a valid zero-cost edge into a nonexistent edge. Slicing by vertex ownership can delete the best route to an endpoint, even when all retained weights and local calculations are correct. These mistakes are especially difficult to find when aggregate throughput improves and the output merely contains plausible but longer distances.

SciPy 1.17.0's [compressed sparse graph documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/sparse.csgraph.html) distinguishes zero-valued dense missing edges, masked dense representations, and nonstored entries in sparse graph representations. Its [shortest_path API](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.csgraph.shortest_path.html) describes algorithms, source indices, distances, predecessor output and limitations for direction-dependent weights. The native fixture below executed SciPy 1.17.0 on a local four-vertex graph. No distributed graph engine, solver cluster or graph throughput measurement is claimed.

## Define graph identity before choosing a method

Assign each vertex an immutable ID that represents the domain object and establish a deterministic mapping from these IDs to contiguous matrix indices. Declare directedness, edge weight units, missing-edge encoding, whether zero is a legitimate value and whether negative values are possible. For a path that represents friction or impedance, zero cost may be a modeled ideal connection or a valid equivalence class. It is not automatically missing. Similarly, a zero-length path from a vertex to itself is different from a zero-weight direct edge linking separate vertices.

Choose a representation that preserves these distinctions. Dense inputs without a masked or special missing-value representation are not equivalent to sparse adjacency when zero is a valid edge weight. Removing explicit zero entries in a sparse matrix may be numerically harmless in ordinary linear algebra, but changes adjacency. Count stored edges and independently count physically valid zero-cost relationships after data conversion, not just the number of nonzero numerical entries.

Multiple observed edges can occur between an ordered pair. The documented [COO to CSR conversion](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.coo_matrix.tocsr.html) combines duplicate matrix coordinates by addition. For parallel alternative routes, a weight sum is often scientifically wrong: a minimum, maximum, an approved route-selection rule or multiple state vertices may be necessary. No universal choice applies. Make the choice explicit, validate on duplicate and contradictory observations, and retain evidence about rejected duplicates or the normalization performed. This avoids inadvertently treating duplicate measurements as serial traversal cost.

For the nonnegative fixture, select Dijkstra's method explicitly and keep the graph directed. A change to undirected traversal changes the problem, and the documentation specifically warns that certain algorithms with directed=False do not handle direction-dependent reverse weights correctly. Do not use that flag as a substitute for a documented symmetrization policy. If negative edge weights represent an actual objective, review the replacement algorithm and negative-cycle behavior; Dijkstra's nonnegative cost assumption is no longer valid. Check the exact algorithm supported in the deployed version rather than relying on an automatically chosen method for reproducibility. Negative or impossible values may also be data-quality faults that should stop the workflow instead of entering a graph calculation.

## Small graph, independent route and deliberate failures

Save the fixture as `scipy_shortest.py`. The edges form directed paths 0 to 1 with cost zero, 1 to 2 with cost three, 0 to 2 with cost eight, and 2 to 3 with cost two. The true minimum route from 0 to 3 is 0,1,2,3 with cost five. The alternative route 0,2,3 costs ten. Vertex 3 has no outgoing path to vertex 0. No real graph data appears in the fixture.

```python
import scipy
import numpy as np
from scipy.sparse import csr_matrix, coo_matrix
from scipy.sparse.csgraph import shortest_path
g=csr_matrix(([0.,3.,8.,2.],([0,1,0,2],[1,2,2,3])),shape=(4,4))
d,p=shortest_path(g,method="D",directed=True,indices=0,return_predecessors=True)
reverse=shortest_path(g,method="D",directed=True,indices=3)[0]
dense=shortest_path(g.toarray(),method="D",directed=True,indices=0)
copy=g.copy(); copy.eliminate_zeros()
lost=shortest_path(copy,method="D",directed=True,indices=0)
part=shortest_path(g[np.ix_([0,2,3],[0,2,3])],
                  method="D",directed=True,indices=0)
dups=coo_matrix(([1.,4.],([0,0],[1,1])),shape=(2,2)).tocsr()
path=[3]
while path[-1]!=0:
    assert len(path)<4
    path.append(int(p[path[-1]]))
path.reverse()
print("SciPy",scipy.__version__)
print("source 0:",d.tolist(),"path to 3:",path)
print("reverse unreachable:",bool(np.isinf(reverse)))
print("dense, removed-zero, missing-vertex:",dense[3],lost[3],part[-1])
print("duplicate coordinates coalesced weight:",dups[0,1])
assert np.array_equal(d,[0.,0.,3.,5.])
assert path==[0,1,2,3] and np.isinf(reverse)
assert dense[3]==lost[3]==part[-1]==10
assert dups[0,1]==5
```

Actual local execution January 1, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scipy_shortest.py
SciPy 1.17.0
source 0: [0.0, 0.0, 3.0, 5.0] path to 3: [0, 1, 2, 3]
reverse unreachable: True
dense, removed-zero, missing-vertex: 10.0 10.0 10.0
duplicate coordinates coalesced weight: 5.0
```

The valid sparse graph has explicit zero for 0 to 1. The dense conversion and elimination of zero entries remove this relationship in their respective representations. Both produce ten instead of five. The third wrong case constructs an induced subgraph retaining vertices 0,2,3 and drops vertex 1; it too returns ten. All three broken procedures still find a valid path. Reachability and finite result alone would not detect the regression. The duplicate-coordinate test shows that an additive sparse construction assigns five when inputs say one and four; this would differ from a minimum-cost parallel-route policy that chooses one. That policy must be implemented and checked before calling the path operation.

The predecessor chain is reconstructed from vertex 3 until the known source is reached with a bounded loop. Its order and edge costs must correspond to the original vertex and edge manifest. In realistic graphs, multiple equally short paths may exist. Distances and valid path sums can agree even if different tie-breaking produces a different predecessor. Specify whether a deterministic path identity is scientifically required, and enforce a tie policy outside the simple distance assertion where necessary. If only distances are required, test independent path validity and cost rather than insisting on an arbitrarily chosen optimal route.

## Partitioning and resource acceptance

Sparse storage of N vertices and E stored edges carries adjacency row pointers, indices and numerical payloads, not E alone. Changing the numerical dtype or index dtype affects capacity. Check actual data array lengths and index representation after construction, including any stored zeros required by the domain. Use a separate budget for working graph conversion, predecessor storage, data movement and output. A small adjacency does not imply a small output distance matrix.

In particular, an all-source dense float64 distance result with one million vertices contains 10^12 entries, or 8 TB of payload. This purely modeled number is already prohibitive for a single ordinary worker before predecessor output or workspace. If only 100 approved source nodes are needed, 100 by 1,000,000 values still require 800 MB of float64 output payload. The `indices` parameter in the documented API allows a set of source vertices for supported methods. Query and retain only the sources required by the scientific question, and avoid requesting predecessor data when neither route verification nor the downstream workflow needs it. The specific method's eligibility and return shape must be checked; not every algorithm supports arbitrary indices. Validate one representative source subset against the reference before issuing larger requests.

A rank-local induced subgraph is not a correct distributed shortest-path algorithm for a graph with crossing edges. A source-partition approach can instead process distinct source lists against a complete accessible graph, but may need graph replication or shared-data capacity and still generate large results. If the graph itself must be distributed, qualify the specific distributed graph engine and verify exchanged frontier and boundary state. Do not use independent local SciPy calls as proof of distributed correctness. A staged crossing-edge case should place the minimum route through multiple partitions and prove the remote edge relaxation affects the accepted output. Track duplicate and missing source IDs if source jobs are retried.

## Procedure for a larger private staging case

Freeze an input manifest describing vertex IDs, ordered edge pairs, units, zero and absent rules, observed duplicate policy, indexing and package version. Use a small hand-calculated graph and a moderate generated graph with trusted known distances, including unreachable pairs and equal-cost alternatives. Independently audit predecessor chains for reachable selected destinations; require original edges and costs, bounded traversal and the declared tie policy. Compare isolated source queries with the corresponding rows of a checked larger output in stable vertex order. Add a controlled input edge with zero cost and ensure the accepted path detects it; add a disconnected vertex and prove unreachable versus zero is retained.

For each candidate record peak RSS, stored entries, effective source count, reachable results, source and vertex ordering, method, output dtype and bytes written, plus time spent constructing and normalizing the graph, running the search and publishing results. Compare time per accepted source search and per required output record, not just traversed edge throughput. Repeat with graphs representing different sparsity, degree skew and crossing-edge patterns. Because source queries can have different reachable subgraphs, report slow-rank tails and memory maxima rather than assigning a global cost per edge from a small uniform graph.

If a representation or sparse preprocessing change produces a path that violates the input ledger, discard the candidate result and restore the previous verified representation. If the output memory estimate exceeds the staging allocation, reduce the approved source batch or revise the algorithm; never remove required graph edges just to fit. Save source, graph digest, output and acceptance assertions in the evidence bundle. A valid technical optimization must preserve the scientific graph as well as the shortest paths actually requested.

## Related engineering guides

- [SciPy connected components across slabs](/writing/scipy-connected-components-slab-stitching/) — cross-domain connectivity correctness.
- [SciPy KD-tree periodic neighbor search](/writing/scipy-kdtree-periodic-neighbor-search-qualification/) — neighbor identity and topology.
- [PETSc sparse preallocation and assembly](/writing/petsc-mpiaij-preallocation-assembly-qualification/) — sparse structure and allocation discipline.
- [HPC Applications](/applications/) and [Reference Library](/library/) — scientific application resources.
