---
layout: post
title: "MATLAB codistributed arrays: qualify row placement and reductions before scaling"
seo_title: "MATLAB Codistributed Array Partition and Reduction HPC Benchmark"
description: "Validate MATLAB R2026b distributed memory, row ownership, collective reductions and bounded gathering before sizing MATLAB Parallel Server workers."
summary: "Build data where workers own it, prove the global index mapping with exact sums, then distinguish worker memory from communication and client memory."
date: "2027-01-01T11:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/matlab-codistributed-array-partition-validation/
tags: [MATLAB, HPC, Distributed Memory, Parallel Computing, Scientific Computing, Collectives]
content_type: How-to
domain: HPC application performance
application: MATLAB
app_family: scientific-computing
---

A MATLAB pipeline that outgrows the memory of one worker needs more than an increase in `parfor` workers. Independent tasks and a distributed array have different ownership and communication models. A pipeline that first builds a large local matrix on the client, then distributes it across workers, can fail at the client before distributed memory is useful. One that collects the entire result on the client can fail at the other end.

This qualification targets the R2026b documentation for Parallel Computing Toolbox and an approved site installation. MathWorks documents the [distributed array model](https://www.mathworks.com/help/parallel-computing/distributed-arrays.html), [building arrays from worker-local parts](https://www.mathworks.com/help/parallel-computing/codistributed.build.html) and [global-to-local indexing](https://www.mathworks.com/help/parallel-computing/distributed.globalindices.html). These are documented APIs, not observed MATLAB performance. MATLAB and Parallel Server are not installed in the local validation environment; the MATLAB fixture below is unexecuted here. A separate integer arithmetic fixture was executed.

## Establish the ownership invariant

Use an isolated, licensed test profile. Check the approved release of MATLAB, Parallel Computing Toolbox, cluster integration and any required Parallel Server entitlements with the site's administrators. Record actual worker count, worker hostname distribution, process/thread configuration, memory request and CPU allocation. A local process pool is suitable for the first correctness check; it does not test inter-node collectives.

The small manufactured array has 11 rows and 3 columns. At global row i and column j, the value is i + 100j. Specify four contiguous row partitions of sizes [3,3,3,2]. Every row is owned once, there is no overlap, and each column has a known exact sum. Construct only the local portion on each worker. For a two-dimensional array, a one-dimensional codistributor places one whole interval of the selected dimension with each worker; a different distribution dimension can change which downstream computations require communication.

Run the arithmetic independently with Python before using a MATLAB pool:

```python
N, C = 11, 3
parts = [3, 3, 3, 2]
offsets = [0, 3, 6, 9]
rows = [[i+100*j for j in range(1,C+1)]
        for off,n in zip(offsets,parts)
        for i in range(off+1,off+n+1)]
assert len(rows) == N and len(set(tuple(r) for r in rows)) == N
s = [sum(r[j] for r in rows) for j in range(C)]
assert s == [1166, 2266, 3366]
print("Partition and known column sums:",s,"PASS")
```

Executed locally January 1, 2027:

```text
Partition and known column sums: [1166, 2266, 3366] PASS
```

This confirms the intended integer values and partition coverage only, not MATLAB distribution or timing.

## Create and check the distributed layout

Run in a fresh MATLAB session with no existing pool. The following uses a four-process local profile; use the institution's approved cluster profile for a later multi-node test, not a guessed profile name or an unrestricted scheduler submission. Keep the small sample identical.

```matlab
assert(isempty(gcp("nocreate")));
p = parpool("Processes",4);
cleanup = onCleanup(@() delete(p));
spmd
    N = 11; C = 3;
    cd1 = codistributor1d(1,[3 3 3 2],[N C]);
    ids = globalIndices(cd1,1);
    L = ids(:) + 100*(1:C);
    D = codistributed.build(L,cd1);
    assert(isequal(getLocalPart(D),L));
    assert(size(L,1)==cd1.Partition(spmdIndex));
end
s = gather(sum(D,1));
assert(isequal(s,[1166 2266 3366]));
clear D L
clear cleanup
```

Keep the default communication-enabled validation in `codistributed.build` initially. Its consistency checks are useful for catching local shape or type mistakes. Skipping those checks is an optimization to consider only after independent ownership proof and supported API review. This small test gathers three numbers, not 33 input elements; a production-sized result should remain distributed unless its consumer genuinely requires local data.

The [sum documentation](https://www.mathworks.com/help/matlab/ref/double.sum.html) explicitly warns that addition order can differ on distributed arrays. The small integer fixture uses exactly representable double values and is deliberately order-insensitive. For scientific floating-point reductions, select absolute and relative tolerances, use a high-quality serial reference for smaller data, and include cancellation-sensitive or near-zero outputs. Do not demand bitwise agreement from every different collective ordering.

## Test memory and communication separately

Run this sequence on a fixed, approved node allocation before crossing nodes:

| Trial | Construction and operation | Evidence sought |
| --- | --- | --- |
| Local | Modest array in a single local workspace | Reference output, client memory and elapsed time |
| Replicate then distribute | Modest same-size matrix in the client, then distribute | Transient client memory and distribution cost |
| Local construction | Worker-owned partitions as above, same data size | Correct ownership and worker memory |
| Local construction plus reduction | Same partitions; compute row-local statistic and cross-worker column reduction | End-to-end result, worker/collective time and bounded client output |

Replicate-then-distribute is a contrast at a safe size, not a recommendation at production size. For a bigger matrix replace the explicit four-way partition with a checked distribution that covers all global rows at the chosen worker count. Validate it first using integer-valued synthetic inputs; use deterministic data keyed by global indices, not worker IDs, so changing the worker count does not change the scientific workload.

Budget at least 8NC bytes for one dense real double matrix before extra copies, local temporaries and runtime overhead. The per-worker payload is 8n_i C for row partition size n_i. Observed peak resident memory must include interpreter, duplicated workspace values, temporary computation buffers and any worker process overhead, rather than just this payload. Keep output shape and postprocessing fixed. Measure pool startup distinctly from data construction, warm operation and result export. Use job accounting and, where already available and authorized, sampled peak resident memory across both worker processes and client. For rows-by-columns comparison separate redistribution cost and repeat the same workload, not a cheaper computation.

If the memory floor improves but elapsed time grows across hosts, inspect reduction size/frequency, worker placement and network wait rather than assuming a larger pool improves capacity. If the client becomes the limiting process, inspect constructor and gather boundaries first. Compare total admitted core-hours per accepted pipeline, including worker startup when a real job cannot reuse a pool.

## Decision and related qualification

Accept the architecture only if all global indices are covered exactly once, the reference outputs pass, the actual memory allocation contains both peak worker and client demand, and target throughput improves enough for its cost. Rollback changes only the session's data layout and pool configuration; retain the established serial or smaller distributed configuration and close the test-owned pool. See [MATLAB pool and thread sizing](/writing/matlab-parfor-worker-thread-sizing/) for independent task execution and [MATLAB GPU transfer versus computation](/writing/matlab-gpu-transfer-compute-benchmark/) for a separate accelerator boundary. Neither proves distributed memory scaling on a physical cluster.

Sources reviewed January 1, 2027: [codistributed.build](https://www.mathworks.com/help/parallel-computing/codistributed.build.html), [globalIndices](https://www.mathworks.com/help/parallel-computing/distributed.globalindices.html), [working with codistributed arrays](https://www.mathworks.com/help/parallel-computing/working-with-codistributed-arrays.html), and [sum](https://www.mathworks.com/help/matlab/ref/double.sum.html).
