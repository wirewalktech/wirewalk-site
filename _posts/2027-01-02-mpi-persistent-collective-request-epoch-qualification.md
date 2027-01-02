---
layout: post
title: Qualify MPI persistent collective requests before reusing solver buffers
seo_title: "MPI 4.1 Persistent Collectives: Initialization Order and Buffer Epochs"
description: Validate persistent collective registration, independent starts, fixed arguments and request completion before benchmarking repeated HPC reductions.
summary: A bounded state oracle rejects mismatched initialization, live buffer access and incomplete epochs; a two-reduction native procedure qualifies reusable request plans.
date: "2027-01-02T07:33:42-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/mpi-persistent-collective-request-epoch-qualification/
tags: [HPC, MPI, Collectives, Solver, Parallel Computing, Benchmarking]
content_type: Technical guide
domain: HPC persistent collective communication and request lifecycle
reference_topics: [networking, parallel-programming, reliability, benchmarking]
---

Iterative solvers, repeated convergence checks and time-stepping codes can reduce collective setup work by retaining a communication plan across iterations. The engineering challenge is that the same plan is no longer an ephemeral call. It binds a communicator, collective parameters and memory addresses to a persistent request, and application code must manage the request's lifecycle. An accelerator staging path or adaptive mesh may move its buffers between steps even when the operation's mathematical expression looks unchanged. A latency improvement measured on the wrong input generation is not an optimization.

Use the [MPI 4.1 persistent collective chapter, section 7.13](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node159.htm) as the interface contract; it deliberately permits optimization of repeated operations without promising a specific implementation's performance. [MPI_Allreduce_init, section 7.13.8](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node167.htm) specifies the persistent all-reduce interface. An implementation providing the relevant MPI 4 API is a prerequisite. Verify the header, library and actual launcher's coherence on the target cluster; merely having one MPI-4 compiler wrapper on a login node is not proof that a job loads that implementation on every node.

## Separate initialization order from execution order

The plan-creation calls are collective and must follow the applicable collective ordering rules. If each rank intends to create a sum request and a maximum request on the same communicator, initialize them in the same order. These calls may block; do not expect independent initialization progress. Identify the operation by a stable application-level plan ID, not by an opaque MPI request handle serialized across processes. The handles belong to the process that created them.

After initialization the two requests are inactive. MPI 4.1 permits ranks to start persistent collective requests in different orders. Once one rank starts a plan, every rank in the communicator must eventually start and finish that operation. A legal difference in initiation order is not permission to wait for plan A on some ranks while ranks that would have to participate in A wait for plan B without ever initiating A. Start both independent plans first, then wait for their completions. A collective started with a persistent request is not interchangeable with a blocking or ordinary nonblocking collective on a peer.

The plan's fixed arguments define its reusable shape. Distinct vector collective input arrays, for example counts and displacement arrays, cannot be changed until the corresponding persistent request is freed. Between activations an application can fill the bound send buffer with the next iteration's data; while a request is active, the send data cannot be changed and the receive result cannot yet be inspected. To change an actual buffer address or plan shape, finish the previous request, free it while inactive, and initialize the replacement collectively. Freeing an active persistent collective request or trying to cancel it is erroneous. Do not use cancellation as a timeout fallback.

```text
collectively agree on communicator and fixed arguments
rank 0   init(sum)   init(max)      rank 1   init(sum)   init(max)
           |           |                       |           |
epoch 1  start sum   start max     epoch 1  start max   start sum
           +----- both active -----+           +----- both active -----+
                   waitall -> checked results, requests inactive
                   next data in same bound buffers
epoch 2          independent starts -> waitall -> validation
                   free inactive requests
```

| Evidence boundary | What must be captured |
| --- | --- |
| Plan identity | Communicator membership/generation, operation, datatype, count and plan ID |
| Registration | Locally bound send/receive storage and fixed vector argument generation, collective creation order |
| Activation | Rank, expected iteration, plan ID, successful start, no concurrent reuse |
| Completion | Completed request and epoch, all expected participants, independently checked result |
| Plan replacement | Last completion, inactive free, new collectively ordered initialization |
| Performance | One-time plan initialization, execution/wait overlap, valid iterations, identical workload scope |

A request's inactive state does not itself provide a result after arbitrary application work. The result is associated with one successfully started and completed activation. In a real scientific solver, require a tolerance or exact oracle suited to the data and reduction. Use small integer reductions for exact launch checks because floating-point sums can change reduction order; do not interpret the toy integral sum below as a numerically validated floating-point all-reduce.

## Test request bookkeeping with a known-answer state model

The standard-library checker below makes a small admission ledger for three synthetic ranks, two independent requests and two iterations. The positive trace starts requests in different orders after uniform initialization. Negative traces simulate application errors without issuing invalid MPI calls. The ledger does not model MPI progress or prove network liveness; it tests the application admission predicate. Event ordering is supplied as synthetic ground truth; a distributed trace needs validated clock or causal ordering and rank-complete capture.

Save as persistent_gate.py.

```python
# A state/identity oracle, not an MPI implementation.
ranks = (0, 1, 2)
plans = ("sum", "max")

def gate(init, traces):
    if any(init[r] != plans for r in ranks):
        return "init_order"
    started, completed = set(), set()
    active = {}
    for r, event, plan, epoch in traces:
        key = (r, plan)
        gen = (r, plan, epoch)
        if event == "start":
            if key in active or gen in started:
                return "active_or_duplicate"
            active[key] = epoch
            started.add(gen)
        elif event == "touch":
            if key in active:
                return "active_buffer_access"
        elif event == "change_shape":
            return "fixed_shape_changed"
        elif event == "complete":
            if active.get(key) != epoch or gen not in started:
                return "unmatched_complete"
            del active[key]
            completed.add(gen)
        else:
            return "unknown_event"
    expected = {(r,p,e) for r in ranks for p in plans for e in (1,2)}
    if active or started != expected or completed != expected:
        return "incomplete_epoch"
    return "PASS"

trace = []
for e in (1,2):
    for r in ranks:
        order = plans if r % 2 == 0 else plans[::-1]
        trace += [(r,"start",p,e) for p in order]
    for r in ranks:
        trace += [(r,"complete",p,e) for p in plans]
init = {r:plans for r in ranks}
cases = [
    ("reordered_starts",init,trace,"PASS"),
    ("reordered_init",{**init,1:plans[::-1]},trace,"init_order"),
    ("active_reuse",init,trace[:1]+trace[:1]+trace[1:],"active_or_duplicate"),
    ("active_touch",init,trace[:1]+[(0,"touch","sum",1)]+trace[1:],"active_buffer_access"),
    ("shape_change",init,trace[:12]+[(1,"change_shape","max",2)]+trace[12:],"fixed_shape_changed"),
    ("missing_rank",init,[x for x in trace if x[:1] != (2,) or x[3] != 2],"incomplete_epoch")
]
for name,initial,events,expected in cases:
    got=gate(initial,events)
    assert got==expected
    print(name,got)
for epoch in (1,2):
    values=[10*epoch+r for r in ranks]
    print(f"reference epoch={epoch} sum={sum(values)} max={max(values)}")
```

```console
$ python persistent_gate.py
reordered_starts PASS
reordered_init init_order
active_reuse active_or_duplicate
active_touch active_buffer_access
shape_change fixed_shape_changed
missing_rank incomplete_epoch
reference epoch=1 sum=33 max=12
reference epoch=2 sum=63 max=22
```

Notice that a rank missing its second iteration is rejected even if all first-iteration values are correct. A shape change while a request happens to be inactive is still invalid for the same persistent plan when it changes the bound arguments. This is the distinction the ledger enforces. In an actual runtime, record each plan's initial communicator generation and buffer generation; the toy labels are not themselves MPI handle validation. Real wait completion may occur independently across ranks and is not a global barrier. The reference check needs every rank's result for the intended iteration, not one lucky rank.

## Run a native positive-only smoke test

On a reserved nonproduction allocation, use the target implementation and compiler wrapper, and capture its library version, node image, fabric transport, MPI launcher and CPU affinity. Keep this qualification separate from any GPU-aware path; ordinary host-memory collectives are tested here. Do not deliberately compile or run mismatched initialization, double-start or invalid buffer mutation on a live cluster. Make those negative cases local model or wrapper tests as above. A native test of an erroneous MPI program can hang; the test cannot reliably distinguish a bad program from a failed fabric.

The following C program is a proposed MPI-4 native procedure, not built or executed against MPI in this run. It uses two different stable send/receive pairs on the same communicator, two integer operations and two activations. Limit this test to a small allocation of two or three ranks; set an administrator-approved job walltime. Use checked API return values, and abort this disposable test as a unit if an error is detected rather than treating one rank's error as a recovery opportunity.

```c
#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>

#define CHECK(x) do { if ((x) != MPI_SUCCESS) { \
    MPI_Abort(MPI_COMM_WORLD, 2); exit(2); } } while (0)

int main(int argc, char **argv) {
    if (MPI_Init(&argc,&argv)!=MPI_SUCCESS) return 2;
    CHECK(MPI_Comm_set_errhandler(MPI_COMM_WORLD,MPI_ERRORS_RETURN));
    int rank, size;
    CHECK(MPI_Comm_rank(MPI_COMM_WORLD,&rank));
    CHECK(MPI_Comm_size(MPI_COMM_WORLD,&size));
    if (size < 2 || size > 3) MPI_Abort(MPI_COMM_WORLD,3);
    int s=0, m=0, sum=0, maximum=0, bad=0, allbad=0;
    MPI_Request req[2];
    CHECK(MPI_Allreduce_init(&s,&sum,1,MPI_INT,MPI_SUM,
            MPI_COMM_WORLD,MPI_INFO_NULL,&req[0]));
    CHECK(MPI_Allreduce_init(&m,&maximum,1,MPI_INT,MPI_MAX,
            MPI_COMM_WORLD,MPI_INFO_NULL,&req[1]));
    for (int e=1; e<=2; ++e) {
        s=m=10*e+rank;
        sum=maximum=-1;
        CHECK(MPI_Start(&req[rank%2]));
        CHECK(MPI_Start(&req[1-rank%2]));
        CHECK(MPI_Waitall(2,req,MPI_STATUSES_IGNORE));
        int expected_sum=10*e*size+size*(size-1)/2;
        int expected_max=10*e+size-1;
        if (sum!=expected_sum || maximum!=expected_max) bad=1;
        printf("rank=%d epoch=%d sum=%d max=%d\n",rank,e,sum,maximum);
    }
    CHECK(MPI_Request_free(&req[0]));
    CHECK(MPI_Request_free(&req[1]));
    CHECK(MPI_Allreduce(&bad,&allbad,1,MPI_INT,MPI_MAX,MPI_COMM_WORLD));
    if (MPI_Finalize()!=MPI_SUCCESS) return 2;
    return allbad!=0;
}
```

Save as persistent.c and use the locally approved MPI wrapper/launcher inside the tiny reserved allocation. The commands below are proposed and were not executed here. Preserve the exact compiler and MPI implementation output in the target evidence; do not copy launcher flags from another site.

```bash
mpicc --version
mpicc -O2 -Wall -Wextra persistent.c -o persistent
mpiexec -n 3 ./persistent
```

For three ranks, require each rank to return sum 33 and maximum 12 in iteration one and sum 63 and maximum 22 in iteration two, independent of line order. Also require the expected number of lines, the correct rank roster, clean collective finalization and success of the enclosing scheduler step. If the installed MPI lacks the initializer symbols, stop the persistent-path test and retain the ordinary collective path. Do not bypass mismatched libraries by selecting another launcher at random.

## Turn a valid smoke result into a procurement test

Compare ordinary nonblocking MPI_Iallreduce with the persistent API under the same computational phase and data distribution. Match message sizes, process placement, fabric rail selection, reduction operator, implementation, transport and numerical acceptance. Measure first activation separately from later ones and include initialization/free in a total cost denominator for the full number of useful iterations. Measure ordinary nonblocking setup over the same phase. If a short workload spends longer creating the persistent plan than it saves across its repetitions, persistent selection is not demonstrated useful for that workload. Use the same overlap window and independent compute; a lower apparent wait time can simply shift cost into another phase.

Exercise steady shapes over increasing iteration counts, infrequent shape replacement, and small and large reductions separately. Preserve a known-answer dataset across repeated starts. Timing-only acceptance cannot distinguish identical data replay from genuine new results. Monitor request count and process resource growth outside the hot loop, record peak memory, and keep node failure and restart outside this positive smoke test. MPI 4.1 does not require a particular performance advantage or failure-recovery model for persistent collectives.

Accept the persistent path only when the request ledger, complete rank/result roster, no active reuse, repeated performance and resource bounds pass. If a gate fails, drain and exit the disposable test, discard results of that generation, and requalify the ordinary collective reference. Do not free an active collective in the hope of rolling back in place. For adaptive solver phases, start over using consistent communicator membership and newly initialized buffers. Related qualification: [neighborhood halo order and ownership](/writing/mpi-neighborhood-collective-halo-order-qualification/) and [MPI layered test methodology](/writing/mpi-layered-test-methodology/).
