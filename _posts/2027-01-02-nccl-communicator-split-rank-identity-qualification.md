---
layout: "post"
title: "NCCL communicator split: qualify child rank identity before reuse"
seo_title: "NCCL communicator split: validate subgroup rank order and membership"
description: "Qualify NCCL communicator split color, key, excluded ranks, ordered all-gather and lifecycle before admitting heterogeneous GPU communication subgroups."
summary: "A deterministic rank ledger and bounded NCCL test procedure detect subgroup ordering mistakes that collective bandwidth and unordered checks cannot expose."
date: "2027-01-02T06:38:36-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/nccl-communicator-split-rank-identity-qualification/"
tags: ["NCCL", "Collectives", "GPU Communication", "Rank Mapping"]
content_type: "Technical guide"
domain: "Accelerator communication subgroup identity"
reference_topics: ["accelerators", "networking", "parallel-programming", "reliability"]
---

Distributed training and scientific workflows can create communication groups inside an existing GPU process set. One group may exchange tensor shards while another owns a pipeline stage, spatial subdomain or independent ensemble. Correctness depends not only on which processes join a subgroup, but also on its rank ordering: the local rank used by a collective can select a different shard offset or root than the caller's original parent rank. A fast all-reduce result can conceal an ordering defect because an integer sum is insensitive to permutation.

The [NCCL 2.26.5 communicator function reference](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2265/user-guide/docs/api/comms.html) describes `ncclCommSplit` as a collective operation over the original communicator. Ranks choosing the same nonnegative color join a child group, while `NCCL_SPLIT_NOCOLOR` indicates a parent rank that will not join a child. Child ordering follows ascending key; ties are settled using the original communicator rank. With a null configuration, a child inherits the parent's configuration. The parent must have no outstanding NCCL operations when splitting. The [NCCL communicator usage guide](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2265/user-guide/docs/usage/communicators.html) explicitly requires participation from every parent rank, including ranks using the no-color value.

A split operation should be treated as a new ordered group generation. It is not a way to mutate an existing rank map while outstanding communications continue, or a mechanism for independently removing failed ranks from a live uncoordinated collective.

## Define the identity contract

At the admission barrier, record an immutable parent generation, parent rank, assigned physical device identity, child color, key, expected child rank and expected member list sorted by child rank. Do not equate a child rank with the world rank of an MPI process, scheduler task ID, ordinal of an exposed CUDA device, or rank in a different child group. Each of these names has a different scope. Many-to-one aliases arise when several jobs see device zero inside their respective allocations.

An intended six-rank arrangement could be:

| Parent rank | Color | Key | Expected child rank |
|---:|---:|---:|---:|
| 0 | 0 | 20 | 2 |
| 1 | 1 | 4 | 1 |
| 2 | 0 | 5 | 0 |
| 3 | 0 | 5 | 1 |
| 4 | 1 | -1 | 0 |
| 5 | no color | 0 | none |

Ranks 2 and 3 tie in key and preserve their relative parent ordering. Parent rank 5 must still enter the collective. Operators may be tempted to skip excluded ranks or use `MPI_Comm_split` and feed the resulting rank into a new NCCL group without keeping a map. That can leave a collective unmatched or produce a different membership/ordering contract from the planned tensor or simulation partitioning.

In a real job, resolve the mapping to the physical GPUs and topology first. A group plan is not evidence that communications traverse the expected links or that resources have been reserved. Run connectivity and fabric checks separately, and do not change group sizes at runtime simply because a topology benchmark returned improved bandwidth. Keep an out-of-band control path, such as the job's MPI/control-plane process set, for agreement on the plan and failure decisions. A host barrier alone does not establish completion of queued GPU work.

## Reproduce the rank map before touching GPUs

This standard-library Python fixture checks that every parent rank has exactly one submitted row, that the synthetic drain flag is true, and that color partitions are ordered by key then parent rank. It uses `None` as a local representation of the no-color case, not the integer C constant. The flag is an input modeling a real precondition, not evidence of native NCCL drain. The ordered result is compared with a hypothetical swapped group. Save as `split_gate.py`.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Parent:
    rank: int
    color: int | None
    key: int
    drained: bool

def split_plan(rows, n):
    if sorted(r.rank for r in rows) != list(range(n)):
        return None
    if any(not r.drained or (r.color is not None and r.color < 0)
           for r in rows):
        return None
    groups = {}
    for r in rows:
        if r.color is not None:
            groups.setdefault(r.color, []).append(r)
    return {c: tuple(r.rank for r in sorted(m, key=lambda x: (x.key,x.rank)))
            for c, m in sorted(groups.items())}

rows = [Parent(0,0,20,True), Parent(1,1,4,True),
        Parent(2,0,5,True), Parent(3,0,5,True),
        Parent(4,1,-1,True), Parent(5,None,0,True)]
plan = split_plan(rows,6)
assert plan == {0:(2,3,0),1:(4,1)}
for c,m in plan.items():
    print('color', c, 'parent ranks by child rank', m,
          'member-bitmask', sum(1 << r for r in m))
observed = {0:(3,2,0),1:(4,1)}
print('wrong-order', 'ACCEPT' if observed == plan else 'HOLD')
print('missing-nocolor', 'ACCEPT' if split_plan(rows[:-1],6) else 'HOLD')
dirty = [Parent(0,0,20,False)] + rows[1:]
print('outstanding-parent-operation',
      'ACCEPT' if split_plan(dirty,6) else 'HOLD')
assert observed != plan
assert split_plan(rows[:-1],6) is None
assert split_plan(dirty,6) is None
```

```console
$ python split_gate.py
color 0 parent ranks by child rank (2, 3, 0) member-bitmask 13
color 1 parent ranks by child rank (4, 1) member-bitmask 18
wrong-order HOLD
missing-nocolor HOLD
outstanding-parent-operation HOLD
```

The ordered map matters even when an unordered group-membership digest agrees. Swapping parent ranks 2 and 3 preserves both the members and their sum; an all-reduce test of only that sum cannot identify the swap. The result collected according to child-rank order can identify it. This fixture computes the intended mapping; it neither sets a communicator nor simulates NCCL collective progress, transport selection, asynchronous failures or performance.

## Run a bounded native acceptance test

The procedure below requires a real NCCL 2.26.5 installation and six explicitly allocated GPUs, one MPI process per distinct physical device, preferably in an isolated development job with a strict scheduler wall-clock limit. Record MPI implementation, CUDA runtime/driver version, NCCL library version from `ncclGetVersion`, device UUIDs, node identifiers and binding policy. Use only job-relative public-safe identifiers outside the team. Confirm visibility using the scheduler's approved binding mechanism: each process in this target harness must see exactly one CUDA device, and the job controller should independently verify that physical device identities within a node are distinct. Never use a shared production training job or intentionally induce a hung split.

Verify that no NCCL_COMM_BLOCKING environment override is forcing a nonblocking configuration; use site-provided scratch job settings for this blocking test. The following target C++ harness uses host MPI for the bootstrap and agreement only, then checks a parent all-reduce, creates children in blocking mode and uses ordered all-gather of parent rank labels. The [collective function reference for NCCL 2.26.5](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2265/user-guide/docs/api/colls.html) specifies the all-gather result position for each sending rank. The [NCCL 2.26.5-1 tagged public header](https://raw.githubusercontent.com/NVIDIA/nccl/v2.26.5-1/src/nccl.h.in) confirms the C API constants and function declarations used here. The native harness was not compiled or run by the local CPU fixture.

Save in scratch as `split_probe.cc`. Every test failure requests process-set abort: this is a deliberately isolated acceptance job, not a recovery mechanism for a live application.

```cpp
#include <mpi.h>
#include <cuda_runtime.h>
#include <nccl.h>
#include <cstdlib>
#include <iostream>
#include <vector>

static void fail(const char *s) {
    std::cerr << s << "\n";
    MPI_Abort(MPI_COMM_WORLD, 2);
    std::exit(2);
}
static void ck(cudaError_t e) {
    if (e != cudaSuccess) fail(cudaGetErrorString(e));
}
static void ck(ncclResult_t e) {
    if (e != ncclSuccess) fail(ncclGetErrorString(e));
}
static void retire(ncclComm_t c) {
    ck(ncclCommFinalize(c));  // blocking configuration in this harness
    ncclResult_t state;
    ck(ncclCommGetAsyncError(c, &state));
    if (state != ncclSuccess) fail("finalization not complete");
    ck(ncclCommDestroy(c));
}

int main(int argc, char **argv) {
    MPI_Init(&argc, &argv);
    int rank, size, devices = 0;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);
    if (size != 6) fail("requires six ranks");
    ck(cudaGetDeviceCount(&devices));
    if (devices != 1) fail("requires one allocated visible device");
    ck(cudaSetDevice(0));

    int version;
    ck(ncclGetVersion(&version));
    if (version != NCCL_VERSION(2,26,5)) fail("unexpected runtime version");
    ncclUniqueId id;
    if (rank == 0) ck(ncclGetUniqueId(&id));
    MPI_Bcast(&id, sizeof(id), MPI_BYTE, 0, MPI_COMM_WORLD);
    ncclComm_t parent = nullptr, child = nullptr;
    ncclConfig_t cfg = NCCL_CONFIG_INITIALIZER;
    cfg.blocking = 1;
    ck(ncclCommInitRankConfig(&parent, size, id, rank, &cfg));
    int original;
    ck(ncclCommUserRank(parent, &original));
    if (original != rank) fail("parent rank mismatch");

    cudaStream_t stream;
    ck(cudaStreamCreateWithFlags(&stream, cudaStreamNonBlocking));
    int *d_in, *d_out;
    ck(cudaMalloc((void**)&d_in, sizeof(int)));
    ck(cudaMalloc((void**)&d_out, 6*sizeof(int)));
    ck(cudaMemcpy(d_in, &rank, sizeof(int), cudaMemcpyHostToDevice));
    ck(ncclAllReduce(d_in, d_out, 1, ncclInt32, ncclSum, parent, stream));
    ck(cudaStreamSynchronize(stream));
    int sum;
    ck(cudaMemcpy(&sum, d_out, sizeof(int), cudaMemcpyDeviceToHost));
    if (sum != 15) fail("parent membership control failed");
    ncclResult_t state;
    ck(ncclCommGetAsyncError(parent, &state));
    if (state != ncclSuccess) fail("parent unhealthy");
    MPI_Barrier(MPI_COMM_WORLD);

    const int colors[] = {0,1,0,0,1,NCCL_SPLIT_NOCOLOR};
    const int keys[] = {20,4,5,5,-1,0};
    int color = colors[rank];
    ck(ncclCommSplit(parent, color, keys[rank], &child, nullptr));
    if (color == NCCL_SPLIT_NOCOLOR) {
        if (child != nullptr) fail("excluded rank received child");
    } else {
        std::vector<int> expected = color == 0 ?
            std::vector<int>{2,3,0} : std::vector<int>{4,1};
        if (!child) fail("missing child");
        int n, cr;
        ck(ncclCommCount(child, &n));
        ck(ncclCommUserRank(child, &cr));
        if (n != int(expected.size()) || cr < 0 ||
            cr >= n || expected[cr] != rank) fail("rank map mismatch");
        std::vector<int> observed(n);
        ck(ncclAllGather(d_in, d_out, 1, ncclInt32, child, stream));
        ck(cudaStreamSynchronize(stream));
        ck(cudaMemcpy(observed.data(), d_out, n*sizeof(int),
                      cudaMemcpyDeviceToHost));
        if (observed != expected) fail("ordered gather mismatch");
        retire(child);
    }
    MPI_Barrier(MPI_COMM_WORLD);
    // Confirm that the parent participates again after child retirement.
    ck(ncclAllReduce(d_in, d_out, 1, ncclInt32, ncclSum, parent, stream));
    ck(cudaStreamSynchronize(stream));
    ck(cudaMemcpy(&sum, d_out, sizeof(int), cudaMemcpyDeviceToHost));
    if (sum != 15) fail("parent reuse failed");
    retire(parent);
    ck(cudaFree(d_out));
    ck(cudaFree(d_in));
    ck(cudaStreamDestroy(stream));
    if (rank == 0) std::cout << "rank, order, and parent reuse checks passed\n";
    MPI_Finalize();
    return 0;
}
```

Compile using the matching MPI compiler wrapper and toolkit/NCCL headers and libraries, with `CUDA_ROOT` and `NCCL_ROOT` set to the site's installed prefixes. If either prefix uses a nonstandard library directory, adapt it to the package installation rather than assuming this path.

```bash
mpicxx -O2 split_probe.cc -I"$CUDA_ROOT/include" -I"$NCCL_ROOT/include" \
  -L"$CUDA_ROOT/lib64" -L"$NCCL_ROOT/lib" -lcudart -lnccl -o split_probe
```

Launch six ranks through the site's approved GPU-aware scheduler, with explicitly arranged one-device visibility per rank and a hard job deadline. For example, a Slurm MPI installation supporting a compatible built-in launch integration can use `srun --ntasks=6 --gpus-per-task=1 --gpu-bind=single:1 ./split_probe` inside a sufficiently sized allocation; confirm binding and MPI/PMI compatibility first and use the established local launcher if different. Do not request six GPUs from a shared live job. Do not treat a healthy exit of rank zero alone as collective success: capture per-rank exit and complete logs. A test that exceeds its deadline, encounters an invalid status or sees a wrong ordered label is held.

## Keep communicator generations explicit

This test uses one stream and serial phases, so the drain precondition has a simple observable boundary. A service with several streams, outstanding asynchronous operations or a nonblocking parent needs a real admission barrier across its known streams and rank set; status polling of a communicator alone is not a completion observation for stream-queued work. In nonblocking mode follow the vendor's documented split progress/error procedure, which can report errors during parent or child operations. Coordinate abort and reclaim any returned child handles as described by the usage guide. Do not publish uncertain results or call unrelated NCCL operations before the documented completion state.

Retire each group only after its owned operations finish and all required members agree on shutdown. NCCL documents the need for finalization completion before destroy and the intra-node collective nature of destruction; never retain stale child handles or rank-offset tables after retirement. Record the next communicator generation explicitly. If split or transport failure occurs, mark the generation unusable and restart the isolated job from a validated application checkpoint according to the site's recovery process rather than reuse ambiguous handles. Abort requests or process termination do not prove a partially executed application operation made no changes; that belongs in the application's state recovery protocol.

Only after the ordered group test passes should bandwidth and collectives be characterized for the actual message-size distribution. Compare with the unsplit baseline and repeat for unique keys, ties, differently ordered parent mappings, multiple children and legitimate excluded ranks. Treat exclusion as a collective admission input, not a simulated rank loss. Include subgroup construction and teardown cost for workloads that do it frequently, and report end-to-end accepted training steps or simulation exchanges rather than raw subgroups created. If performance regresses or group identity is not reproducible, retain the previous valid communicator topology. See [GPU rank affinity](/writing/gpu-rank-affinity-contract/), [NCCL multiple-communicator launch order](/writing/nccl-multiple-communicator-launch-order-qualification/) and [NCCL asynchronous completion recovery](/writing/nccl-async-completion-recovery-acceptance/) for neighboring placement, ordering and failure controls.
