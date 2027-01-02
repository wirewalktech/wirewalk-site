---
layout: post
title: Qualify MPI neighborhood collective ordering before accepting halo exchange
seo_title: 'MPI Neighborhood Alltoallv: Halo Ordering and Ownership Validation'
description: Verify graph neighbor order, per-edge counts, displacement units and scientific halo identity before benchmarking sparse MPI communication on HPC fabrics.
summary: A four-rank directed-graph packing oracle exposes sorted-neighbor mistakes; a versioned test plan separates correct sparse exchange from fabric performance.
date: "2027-01-02T06:38:36-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/mpi-neighborhood-collective-halo-order-qualification/
tags: [HPC, MPI, Halo Exchange, Distributed Graph, Parallel Computing, Benchmarking]
content_type: Technical guide
domain: HPC communication and scientific mesh partitioning
reference_topics: [networking, parallel-programming, benchmarking, reliability]
---

A finite-volume simulation with an irregular partition can have a different number of halo values on every boundary. Its communication graph can also change after remeshing, cell migration or load balancing. The natural optimization is to replace a long sequence of point-to-point calls with a neighborhood collective over a communicator containing the sparse graph. But a job can finish, produce the expected count of bytes, and populate the wrong ghost cells. More purchased network bandwidth does not correct a process-to-boundary identity mismatch. The question worth qualifying before a fabric benchmark is whether every field in the outgoing and incoming data is still associated with the correct neighbor and mesh generation.

This guide uses the MPI 4.1 standard, dated November 2, 2023, as the interface baseline. The [distributed graph constructor](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node227.htm), [topology inquiries](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node228.htm), [general neighborhood collective rules](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node232.htm) and [neighborhood alltoall](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node234.htm) describe the intended semantics. Verify support in the actual MPI release and language binding installed in the candidate software environment. The executed Python fixture below is a packing/identity model, not a native MPI transport test, latency result or application run.

## Separate the two adjacency lists

For a distributed graph, a process can have different incoming sources and outgoing destinations. A directed graph is useful when, for example, one coarse grid block supplies interpolated values to several fine-grid blocks. The source process might not need the inverse transfer at that same stage. The distributed-graph interfaces are not restricted to a symmetric mesh. MPI requires the edge description to be consistent across the processes, including corresponding edge weights when used. The existence of an edge is not a message by itself. All processes in the communicator must participate in the neighborhood collective, including those whose degree is zero.

After constructing the topology communicator, query the local indegree and outdegree using MPI_Dist_graph_neighbors_count, allocate corresponding arrays, then query actual source and destination sequences with MPI_Dist_graph_neighbors. The lists are in the topology communicator's rank space. If process reordering is permitted, the new communicator's rank may differ from its old rank; translate application ownership into the right communicator or disable reordering for the initial controlled test. For distributed graphs returned adjacency order matters; do not substitute a sorted neighbor list, a rank's old indexing convention or a local geometry traversal order. Cartesian and general graph conventions differ; this guide's primary target is the distributed-graph case.

MPI_Neighbor_alltoallv uses data arrays sized to the number of outgoing and incoming edges respectively. Send counts and displacements describe blocks in destination order; receive counts and displacements describe blocks in source order. Its displacements are in units of the extent of the corresponding datatype, not universally bytes. MPI_Neighbor_alltoallw has a different byte-displacement contract. For each matched transfer the send and receive type signatures must agree. A vector of the expected number of scalar values is insufficient if its datatype layout, indexing or meaning is wrong.

Use distinct application-level identity keys. A possible immutable key is (communicator generation, mesh generation, source rank in graph communicator, destination rank in graph communicator, field identifier, boundary ID). If multiple edges to one process are legal in the workload, rank alone does not distinguish them. Explicitly retain edge multiplicity and agreed ordering or aggregate the boundary records for one neighbor into a tagged block. The fixture uses exactly one edge per directed pair; it is not a proof for multigraphs.

| Object | Owned by | Qualification question |
| --- | --- | --- |
| Mesh boundary IDs | Scientific partitioner | Does each halo value belong to the right global entity? |
| Graph rank space | MPI topology communicator | Is every boundary owner translated to the correct rank? |
| Outgoing pack layout | Source | Does block i belong to returned destination i? |
| Incoming unpack layout | Consumer | Does block j map to returned source j and correct ghost IDs? |
| Counts, displacement and datatype | Matched endpoints | Are all element extents and bounds valid, with no receive overlap? |
| Generation | All participants | Was the topology rebuilt and old communication retired consistently? |

## Run an identity oracle on a local directed graph

The following model uses four deliberately nonascending source lists, independently specified destination lists and variable-sized synthetic integer blocks. Every block is marked with its source, destination and index. It tests the actual packing and unpacking arithmetic of the modeled exchange: the mailbox substitutes for MPI. It does not implement MPI ordering, transport, progress, datatype extent or communicator construction. A second interpretation of the same received blocks incorrectly sorts the source IDs; equal element counts cannot rescue it.

Save this as mpi_neighbor_order.py. The recorded transcript was produced using the local Python 3 interpreter, with no cluster connection.

```python
# Model of metadata/packing only; no MPI runtime.
sources = ((3,2),(3,0),(1,0),(2,1))
destinations = ((2,1),(3,2),(0,3),(1,0))

def markers(src, dst):
    return [1000*src + 10*dst + k for k in range(1+(src+dst)%3)]

def pack(blocks):
    counts = tuple(map(len, blocks))
    offsets = tuple(sum(counts[:i]) for i in range(len(counts)))
    return counts, offsets, [v for block in blocks for v in block]

def unpack(counts, offsets, payload):
    return [payload[o:o+c] for c,o in zip(counts, offsets)]

# Directed edges must agree at both endpoints.
send_edges = {(src,dst) for src, row in enumerate(destinations) for dst in row}
recv_edges = {(src,dst) for dst, row in enumerate(sources) for src in row}
assert send_edges == recv_edges and len(send_edges) == 8
mail = {}
for rank, row in enumerate(destinations):
    c, d, payload = pack([markers(rank,dst) for dst in row])
    for dst, block in zip(row, unpack(c,d,payload)):
        mail[rank,dst] = block
wrong = 0
for rank, row in enumerate(sources):
    c, d, payload = pack([mail[src,rank] for src in row])
    blocks = unpack(c,d,payload)
    valid = all(block == markers(src,rank)
                for block,src in zip(blocks,row))
    bad = sum(block != markers(src,rank)
              for block,src in zip(blocks,sorted(row)))
    assert valid
    wrong += bad
    print(f"rank={rank} sources={row} counts={c} displs={d} "
          f"identity=PASS sorted_wrong_blocks={bad}")
assert wrong == 8
print(f"modeled edges={len(send_edges)} sorted_wrong_blocks={wrong}")
```

```console
$ python mpi_neighbor_order.py
rank=0 sources=(3, 2) counts=(1, 3) displs=(0, 1) identity=PASS sorted_wrong_blocks=2
rank=1 sources=(3, 0) counts=(2, 2) displs=(0, 2) identity=PASS sorted_wrong_blocks=2
rank=2 sources=(1, 0) counts=(1, 3) displs=(0, 1) identity=PASS sorted_wrong_blocks=2
rank=3 sources=(2, 1) counts=(3, 2) displs=(0, 3) identity=PASS sorted_wrong_blocks=2
modeled edges=8 sorted_wrong_blocks=8
```

The eight wrongly interpreted blocks are results of this synthetic input, not the observed number of faults in any deployed solver. In particular, several equal-length transfers still fail the identity test. A sum over all values might remain identical after permutation, and a round trip that uses the same erroneous permutation in both directions could also pass. Use an independent global ID oracle at the consumer, not just aggregate bytes or a checksum generated from the consumer's own incorrect mapping.

## Stage an MPI implementation test

The corresponding native test is intentionally deferred: the local Open MPI 5.0.7 wrapper was present but compilation failed because mpi.h was unavailable. No valid native executable ran here. In a reserved isolated test allocation, use the supported development headers, wrappers and launcher from a single MPI installation. Record the exact implementation and version on each participating node and the selected transport, process manager, compiler flags, CPU binding, operating-system image and fabric interface. Prevent production data access. Start with four ranks on one node, small host buffers and a timeout. Then repeat the same identity contract across two or more approved test nodes without changing message sizes or rank topology.

For a native implementation, construct the directed graph from the fixture using MPI_Dist_graph_create_adjacent with reorder disabled; pass the explicit incoming and outgoing edge arrays and MPI_UNWEIGHTED for both weights. Query indegree and outdegree, then obtain the actual arrays from MPI_Dist_graph_neighbors. On each process, use those returned destinations to construct block payloads and counts. Exchange one integer count per edge with MPI_Neighbor_alltoall. Compute prefix displacements in integers for use with MPI_INT; check sizes and addition for overflow before allocating. A receive count is untrusted as a memory-size input until range-checked against the agreed small test maximum. Use MPI_Neighbor_alltoallv to exchange the data, using each returned source ID to derive an independent expected marker. Reject any count, entity ID, offset or payload mismatch. Have every process complete the same collectives and reduce the identity status. On a test failure use coordinated termination and preserve the first error rather than letting a rank continue into a later mismatched collective call.

Compile your implementation of the target harness with your approved mpicc and bounded local launcher; if the toolchain cannot compile it, stop and resolve that prerequisite before proceeding; use the versioned MPI standard above as the function signature reference. To test the actual scientific solver, replace markers with a manufactured-solution test: assign each global cell a unique analytic value, partition the mesh and verify every received halo field against the global entity ID. Confirm numerical tolerances and conservation budgets independently. Empty halos, irregular cell counts, disconnected graph portions, nonperiodic Cartesian boundaries, and zero-count blocks need their own controlled inputs. Test multipliers, displacements and datatype extents rather than converting element offsets to byte offsets by habit.

For dynamically rebalanced scientific workloads, treat a topology or buffer-layout change as a communicator generation boundary. Complete or otherwise resolve prior requests before destroying the old object, handle all participants consistently and establish the new owner map before use. Do not reuse persistent request layout or buffers for a different topology. Reordering enabled, derived datatypes, GPU-resident payloads and nonblocking collectives require additional tests; separate datatype correctness from accelerator pointer support, device synchronization and actual communication overlap. The initial tests intentionally keep those factors absent.

## Performance, acceptance and recovery

Collect valid completed timestep throughput after correctness passes, not simply the number of neighborhood calls issued. Use the same mesh, halo byte sizes, iterations, process placement and arithmetic across a point-to-point baseline and collective candidate. Keep a count or canonical digest of accepted halo values, scalar residual and conservative field checks; a throughput ratio is meaningless if one method silently discarded updates. Include compute/packing time, exchange completion, unpacking and downstream kernel readiness. When comparing inter-node results, record topology and failure/retry evidence; a sparse graph is a logical layout, not proof that MPI placed ranks or routed traffic optimally. MPI's potential to optimize static schedules is not a guarantee of better elapsed time.

Reject deployment if any identity check fails even when network counters look excellent, if actual neighbor sequences were not retained, if old and new generations overlap without a defined protocol, or if buffer extents and datatype contracts are unknown. A staging run that hangs should be stopped using the approved allocation tooling and its timeout; record rank and operation state before retrying. Retain the known-correct point-to-point implementation or previous validated build as rollback, with the same mesh checkpoint and a clean communicator. Do not attempt to recover unknown partial halo state by blindly repeating an exchange.

A useful procurement requirement is therefore not that a provider implements one named MPI operation fastest. Require the versioned MPI semantics, correct identity-aware sparse exchange across the intended rank mapping, defensible timing of **valid scientific progress**, and a comparable slow-path baseline. If one of those is missing, the topology, communication software or mapping policy is not qualified for that solver.

## References and related work

- MPI Forum, MPI 4.1: [distributed graph construction](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node227.htm), [inquiries](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node228.htm), [neighborhood rules](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node232.htm), [alltoall](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node234.htm).
- [MPI layered test methodology](/writing/mpi-layered-test-methodology/) and [partitioned readiness generation qualification](/writing/mpi-partitioned-readiness-generation-qualification/) cover transport testing and asynchronous lifecycle boundaries respectively.

Related engineering method: [Qualify MPI persistent collective requests before reusing solver buffers](/writing/mpi-persistent-collective-request-epoch-qualification/).
