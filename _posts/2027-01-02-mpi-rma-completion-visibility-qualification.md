---
layout: post
title: "Qualify MPI RMA completion before handing a scientific tile to its consumer"
seo_title: "MPI RMA Completion: Flush, Consumer Visibility and Epoch Validation"
description: "Separate local completion, target completion and target-side visibility in a passive-target MPI 4.1 protocol before accepting one-sided HPC communication."
summary: "An executed independent public/private-window model checks two permitted completion timings and rejects early consumer notification; a native staged test is provided separately."
date: "2027-01-02T00:33:24-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/mpi-rma-completion-visibility-qualification/
tags: [HPC, MPI, RMA, Fabric, Scientific Computing, Acceptance]
content_type: Technical guide
domain: HPC networking and fabrics
reference_topics: [networking, reliability, benchmarking, parallel-programming]
---

One-sided communication can make a distributed scientific array easier to update without matching every data transfer to a target receive. A remote-memory-access (RMA) pipeline might produce a tile, put it into a neighbor's MPI window, reuse its local buffer and proceed to the next iteration. But the sender's local completion, the remote update and the consumer's ability to read a consistent value are different boundaries. Delivering a ready message at the wrong boundary can let the consumer process the previous generation even if all operations later finish and the run appears successful. A fast one-sided program with stale results is not an optimization.

The MPI Forum's normative [MPI 4.1 standard](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report.pdf), published November 2023, describes one-sided communications in Chapter 12. See the PDF's section 12.5.4, Flush and Sync (printed pages 601–603), and 12.7, Semantics and Correctness. Use the actual MPI implementation and provider for execution qualification; the standard does not predict which hardware transfer path is taken. A small independent model here tests a host-side evidence contract, not a provider or collective benchmark.

## Three separate completion questions

For a passive target access epoch, distinguish these operations and obligations:

| Boundary | What it settles | What remains |
| --- | --- | --- |
| Return from MPI_Put | Operation issued | Origin buffer reuse and remote completion need the specified synchronization |
| MPI_Win_flush_local(rank, win) | Outstanding operations from this caller to that target and window complete at origin | Target-side completion is not guaranteed |
| MPI_Win_flush(rank, win) | Those operations are completed both at origin and target | A consumer still needs a notification and appropriate window-memory synchronization |
| MPI_Win_sync(win) | Synchronizes public/private copies in separate model, or orders appropriate memory accesses for unified model | Does not complete outstanding RMA or create an epoch |
| MPI_Win_unlock_all(win) | Ends caller's lock-all access epoch with completion semantics | Other origins and consumer lifecycle still require coordination |

A flush is scoped to its calling process, target and window. It is not a global completion signal for transfers issued by other ranks. Flush-all variants apply to processes targeted by the caller on that window, not every origin in a job. The caller can reuse a put source after local completion, and an MPI_Get result may be read after its origin completion according to the contract. It still cannot infer that a put has necessarily completed at its target. Actual completion may occur earlier than the latest point guaranteed by MPI. Observing an early result in a particular run does not establish a permissible dependency on it.

With the separate memory model, local ordinary memory accesses operate on a private copy and RMA updates operate on the public copy. A target-side sync is needed in this controlled protocol to reconcile visibility after it has received correct completion authorization. The unified model makes public and private copies logically identical, but synchronization and ordering still matter, and the same ordered notification/sync pattern can be tested for both. Check the window model attribute rather than infer it from vendor branding or shared-memory topology. Calling sync before an origin has actually completed pending operations is not a substitute for transferring that completion evidence.

A conservative one-writer-per-tile protocol assigns each object an explicit generation number and disjoint target range. The target must have initialized that window and entered the synchronization regime before the origin starts. The origin initiates the transfer, optionally uses local flush to reclaim send buffers, calls the appropriate remote-completion operation and only then notifies the exact target of the completed generation. The target consumes after notification and its required memory synchronization. It sends a generation-specific acknowledgement when the tile is safe for reuse, not merely when notified. Do not permit the next write or local store to the region before its preceding consumer has ended. A ready notification from one generation does not authorize the next and a synchronizing ordinary read must not race with a later writer.

MPI barriers can be useful for arranging controlled initialization before a test starts. A barrier alone must not be credited as completion of outstanding RMA or visibility of arbitrary concurrent local stores. Record the actual completion routines alongside the application protocol. If multiple origins update a tile, the single-writer proof does not apply. Use a well-defined ownership decomposition or correctly specified atomic accumulation and synchronization, and verify its mathematical correctness and concurrent access rules separately.

## Execute an independent completion-timing model

The following tiny Python model deliberately represents the separate model as distinct public and private slot values. It permits either early remote delivery or delivery delayed until full flush, even though origin completion has been observed. These are two abstract timing choices permitted by the distinctions above, not a simulation of all MPI interleavings, window synchronization or transport algorithms. The model keeps the private slot unchanged until a consumer-side synchronization step. In both paths the local completion observation is insufficient evidence to notify the consumer. Save as mpi_rma.py:

```python
from dataclasses import dataclass
@dataclass
class Slot:
    private: int = -1
    public: int = -1
    pending: int | None = None
    origin_reusable: bool = False
    remote_complete: bool = False
    notified: bool = False
    def put(self, value):
        assert self.pending is None
        self.pending = value
    def local_flush(self, early_delivery):
        self.origin_reusable = True
        if early_delivery:
            self.public = self.pending
    def remote_flush(self):
        assert self.pending is not None
        self.public = self.pending
        self.origin_reusable = True
        self.remote_complete = True
    def notify(self):
        assert self.remote_complete, "no remote completion evidence"
        self.notified = True
    def sync(self):
        assert self.notified, "no consumption authorization"
        self.private = self.public
# Two permitted illustrations of completion timing, not MPI executions.
for early in (False, True):
    s = Slot()
    s.put(37)
    s.local_flush(early)
    assert s.origin_reusable and s.public == (37 if early else -1)
    try:
        s.notify()
    except AssertionError:
        pass
    else:
        raise AssertionError("local completion promoted")
    print("local flush", "early" if early else "late",
          "public", s.public, "notify held")
    s.remote_flush()
    assert s.public == 37 and s.private == -1
    s.notify()
    s.sync()
    assert s.private == 37
    print("remote completion + notify + sync: private", s.private)
print("both allowed timing choices reconcile to 37")
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python mpi_rma.py
local flush late public -1 notify held
remote completion + notify + sync: private 37
local flush early public 37 notify held
remote completion + notify + sync: private 37
both allowed timing choices reconcile to 37
```

The recorded output is from the Python model, not MPI. Both timing illustrations reached the correct consumer value after remote completion, notification and modeled synchronization. The first deliberately leaves the public value old following local flush; the other allows it to be early. An early observation never authorizes consumption. The fixture does not test actual MPI memory models or performance. The local Open MPI wrapper was present (reported Open MPI 5.0.7), but a separate native compile attempt failed because mpi.h was unavailable, and mpi4py was not installed. No MPI run or fabric measurement was made. This is a planned native acceptance procedure, not a claimed successful cluster test.

## Run the native known-answer test on approved staging hosts

Use the following program on a build host with MPI 4.1-compatible development headers, compiler wrapper and a qualified runtime. It allocates one integer per rank and requires exactly two ranks. Each rank establishes a lock-all epoch, initializes locally, syncs and participates in a startup barrier before communication. Rank 0 puts 37 to rank 1, flushes locally and reuses the origin variable, flushes at target and sends a specific notification. Rank 1 waits for that message, synchronizes and checks the value, then acknowledges. Rank 0 also reads the stable target value through MPI_Get, checking it after local flush. This uses expected isolated buffers with no concurrent overlapping accesses. It is deliberately positive, not an unsafe race demonstration.

The source below is a proposed native program; no output transcript is asserted for it.

```c
#include <mpi.h>
#include <stdio.h>
#define CHECK(c) do { if (!(c)) MPI_Abort(MPI_COMM_WORLD,9); } while (0)
int main(int argc, char **argv) {
    MPI_Init(&argc,&argv);
    int n, rank, *buf, *model, present;
    MPI_Comm_size(MPI_COMM_WORLD,&n);
    MPI_Comm_rank(MPI_COMM_WORLD,&rank);
    CHECK(n == 2);
    MPI_Win w;
    MPI_Win_allocate(sizeof(int),sizeof(int),MPI_INFO_NULL,
                     MPI_COMM_WORLD,&buf,&w);
    MPI_Win_get_attr(w,MPI_WIN_MODEL,&model,&present);
    CHECK(present && (*model==MPI_WIN_UNIFIED || *model==MPI_WIN_SEPARATE));
    MPI_Win_lock_all(0,w);
    *buf=-1;
    MPI_Win_sync(w);
    MPI_Barrier(MPI_COMM_WORLD);
    int signal=1;
    if(rank==0) {
        int src=37;
        MPI_Put(&src,1,MPI_INT,1,0,1,MPI_INT,w);
        MPI_Win_flush_local(1,w);
        src=99;
        MPI_Win_flush(1,w);
        MPI_Send(&signal,1,MPI_INT,1,10,MPI_COMM_WORLD);
        MPI_Recv(&signal,1,MPI_INT,1,11,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
        CHECK(signal==37 && src==99);
        int got=-1;
        MPI_Get(&got,1,MPI_INT,1,0,1,MPI_INT,w);
        MPI_Win_flush_local(1,w);
        CHECK(got==37);
        MPI_Win_flush(1,w);
        printf("window=%s, sent=37, read=%d\n",
               *model==MPI_WIN_UNIFIED?"unified":"separate",got);
    } else {
        MPI_Recv(&signal,1,MPI_INT,0,10,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
        MPI_Win_sync(w);
        CHECK(*buf==37);
        signal=*buf;
        MPI_Send(&signal,1,MPI_INT,0,11,MPI_COMM_WORLD);
    }
    MPI_Win_unlock_all(w);
    MPI_Win_free(&w);
    MPI_Finalize();
    return 0;
}
```

For example with Open MPI 5.0.7, the local-only compile and run procedure is:

```bash
mpicc -show
mpiexec --version
mpicc -std=c11 -O2 -Wall -Wextra rma.c -o rma
timeout 30s mpiexec --host localhost:2 -n 2 ./rma
```

Run only in a disposable approved directory on a host with two allocated CPU slots, matching runtime environment and verified local-only launcher arguments. For two allocated staging nodes adapt launcher and binding according to the scheduler's documented MPI integration. Do not launch remote ranks on unallocated nodes. The program should report one of the declared window models and a value of 37, or fail; this is an acceptance expectation, not a prior observed native result. Collect the actual window model and runtime version. The default MPI error handler is assumed for unexpected native failures; a watchdog should bound the tiny isolated test. An approved scheduler allocation and safe cleanup are separate preconditions.

Next extend the staging test with deterministic per-generation values at several disjoint target offsets, no overlapping accesses, an acknowledgement before the next generation, and exact checksum or physical observable comparison. Include an ordinary two-sided communication baseline with the same ownership and consumer acknowledgements; count completed correct iterations rather than issued operations. Measure local-buffer release, target-completion latency and consumer readiness separately, because they may differ significantly for different transfer sizes, transports and progress mechanisms. Compare identical ranks, memory kind, topology and payload. Test only host memory first; device-specific MPI RMA support must be independently confirmed before using accelerator memory. Stop if any generation or result differs rather than record an impressive timing of incorrect communication.

If a rank fails or a watchdog expires, keep the last complete application generation and abort the isolated run with its approved launcher or scheduler signal. Do not assume another process can continue using an MPI window after a participant fails. Recovery requires the application's separately supported failure model, agreed communicator/window lifecycle and data reconciliation. Return to the previously validated communication implementation before cluster-wide optimization; do not silently replace a remote flush with local flush as a rollback. The gate for adoption is numerical correctness, ordered consumption, supported memory and fabric path and meaningful completed-work improvement under a controlled comparison.

Related guides: [Partitioned MPI readiness](/writing/mpi-partitioned-readiness-generation-qualification/), [Bounded MPI request windows](/writing/bounded-mpi-request-window/), and [MPI layered test methodology](/writing/mpi-layered-test-methodology/).
