---
layout: post
title: "Qualify Open MPI ULFM recovery by completed scientific work after rank loss"
seo_title: "Open MPI 5.0.10 ULFM: Rank Failure, Shrink and Correctness Testing"
description: "Test ULFM process-failure detection, communicator revocation and shrink, work reassignment, scheduler cleanup and scientific correctness."
summary: "A constrained MPI fault-tolerance canary checks whether surviving ranks actually reconstruct a fixed workload after a controlled test process exits."
date: "2027-01-01T10:23:00-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/openmpi-ulfm-process-loss-acceptance/
tags: [HPC, MPI, ULFM, Fault tolerance, Slurm, Scientific computing]
content_type: Technical guide
domain: HPC cluster reliability
---

A parallel job that continues after a process disappears has not necessarily recovered its scientific result. The missing rank may have owned a piece of the domain, an ensemble member or an output buffer. Recovering communication and recovering application state are separate engineering problems.

**Evidence boundary:** proposed test based on the [Open MPI 5.0.10 ULFM guide](https://docs.open-mpi.org/en/v5.0.10/features/ulfm.html) and associated function references, checked January 1, 2027. No actual ULFM run, node failure or production scheduler measurement was performed; the local compiler wrapper lacks MPI C headers. The application needs explicit ULFM-aware recovery code.

## Establish what the release supports

User-Level Fault Mitigation (ULFM) in this Open MPI release is documented as an extension to MPI. The implementation supports fault-related errors, revocation of a damaged communicator, agreement and construction of a communicator that excludes failed processes. Remaining ranks are numbered consecutively in the new communicator. An old rank index is therefore no longer safe as an unqualified identity.

The release guide identifies `ob1` as the fully adapted PML and does not endorse the UCX PML for production ULFM use. Read the component limitations before deciding which network transports or collective options are admissible. The guide specifically limits fault tolerance for topology, MPI file and RMA operations. This is not a promise that any application or accelerator communication library can continue automatically.

An intended deployment must record its exact Open MPI, PRTE and transport build, how ULFM was compiled, its effective runtime options, and scheduler integration. Under Slurm, the guide recommends starting `mpirun` **inside** a scheduler allocation instead of launching ranks directly through `srun`.

## Construct a small, disposable rank-loss test

Use a new lab allocation with four CPU processes, no credentials or persistent scientific data, and a short scheduler wall-time bound. The following C canary computes a fixed work set of nineteen independent integer contributions both in a healthy communicator and after a selected test process exits. It does not touch devices, networks beyond MPI communication, other processes or shared data. The optional `fail` argument causes only original rank 1 **of this test program** to exit before the subsequent barrier. Never use a process-kill test instruction targeting an existing job.

When an expected error is returned, each surviving participant revokes the old communication context and shrinks it. The canary rejects an unexpected survivor count. It starts the whole tiny work set again on the new participants, which avoids duplicate committed effects. A real checkpointed solver needs a quite different state recovery protocol.

Save as `ulfm_canary.c`:

```c
#include <mpi.h>
#include <mpi-ext.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void require(int rc) {
    if (rc != MPI_SUCCESS) {
        char msg[MPI_MAX_ERROR_STRING]; int len;
        MPI_Error_string(rc, msg, &len);
        fprintf(stderr, "Unexpected MPI error: %.*s\n", len, msg);
        MPI_Abort(MPI_COMM_WORLD, 10);
        exit(10);
    }
}
int main(int argc, char **argv) {
    int oldrank, initial, rank, size, rc, kind;
    int inject = argc == 2 && strcmp(argv[1], "fail") == 0;
    MPI_Comm work;
    if (MPI_Init(&argc, &argv) != MPI_SUCCESS) return 1;
    require(MPI_Comm_set_errhandler(MPI_COMM_WORLD, MPI_ERRORS_RETURN));
    require(MPI_Comm_rank(MPI_COMM_WORLD, &oldrank));
    require(MPI_Comm_size(MPI_COMM_WORLD, &initial));
    if (initial != 4) MPI_Abort(MPI_COMM_WORLD, 11);
    require(MPI_Barrier(MPI_COMM_WORLD));
    if (inject && oldrank == 1) _Exit(71);

    rc = MPI_Barrier(MPI_COMM_WORLD);
    if (inject) {
        if (rc == MPI_SUCCESS) MPI_Abort(MPI_COMM_WORLD, 12);
        require(MPI_Error_class(rc, &kind));
        if (kind != MPIX_ERR_PROC_FAILED && kind != MPIX_ERR_REVOKED)
            require(rc);
        require(MPIX_Comm_revoke(MPI_COMM_WORLD));
        require(MPIX_Comm_shrink(MPI_COMM_WORLD, &work));
    } else {
        require(rc);
        require(MPI_Comm_dup(MPI_COMM_WORLD, &work));
    }
    require(MPI_Comm_set_errhandler(work, MPI_ERRORS_RETURN));
    require(MPI_Comm_rank(work, &rank));
    require(MPI_Comm_size(work, &size));
    if (size != (inject ? 3 : 4))
        MPI_Abort(work, 13);

    int local[3] = {0, 0, 0}, total[3];
    for (int i = rank + 1; i <= 19; i += size) {
        local[0]++;
        local[1] += i;
        local[2] += i*i;
    }
    require(MPI_Allreduce(local, total, 3, MPI_INT, MPI_SUM, work));
    int good = total[0] == 19 && total[1] == 190 && total[2] == 2470;
    require(MPIX_Comm_agree(work, &good));
    printf("old=%d new=%d size=%d complete=%d sum=%d sumsq=%d agree=%d\n",
           oldrank, rank, size, total[0], total[1], total[2], good);
    fflush(stdout);
    require(MPI_Comm_free(&work));
    rc = MPI_Finalize();
    return rc == MPI_SUCCESS && good ? 0 : 14;
}
```

The canary's sums are exact invariants for this deliberately small workload; they are not a general-purpose uniqueness proof. In a real ensemble, validate the full expected set of task IDs and the associated output digests with an independent ledger.

Inside the approved allocation, after checking the executable is built for the local supported Open MPI release:

```bash
mpirun --version
mpicc --showme:version
ompi_info --param pml all
mpicc -std=c11 -Wall -Wextra -O2 ulfm_canary.c -o ulfm_canary
timeout 45s mpirun --with-ft ulfm --mca pml ob1 -n 4 ./ulfm_canary
timeout 45s mpirun --with-ft ulfm --mca pml ob1 -n 4 ./ulfm_canary fail
```

Use a scheduler cleanup limit independently of the local timeout. Do not force a transport that is inappropriate to the platform. If the compiler lacks extension headers, runtime cannot select the supported PML, or the scheduler's process cleanup policy prevents recovery, hold the qualification rather than changing production configuration. The canary itself deliberately does **not** attempt repeated failures: a second failure belongs to a separate reviewed case.

## Interpret detection, shrink and recovery separately

In the fault test the expected original survivors are ranks 0, 2 and 3, renumbered 0, 1 and 2. Require all survivors to report the same three exact invariants, agreement success, and successful cleanup. Capture all rank records, their original and new identities, time to return the first failure, time to form the replacement communicator, finalization outcome and scheduler-state readback. A killed process or launcher can cause a nonzero job status even if surviving processes printed correct results; document the scheduler's actual exit-code policy and route it to operations review. Do not turn a nonzero status into an unconditional success.

An application that emits a checkpoint during failure detection must not promote that checkpoint until it knows the corresponding application state was globally accepted. The canary starts the computation over, so it exercises none of the persistent state repair, GPU collective, I/O or topology caveats. Compare recovery with the simpler fallback of restarting the entire workload from the prior accepted checkpoint: include extra healthy-run overhead, lost work, time to reconstruct, solver correctness and allocation constraints.

A timeout, absent survivor, unsupported transport, conflicting task IDs, failed agreement or incomplete scheduler cleanup is a hold. End the disposable allocation using the approved scheduler procedure; keep captured logs and no persistent rank-failure configuration. Repeat fault-free baseline before any new recovery experiment.

## References and related guides

- [Open MPI 5.0.10 ULFM, scheduler support and component limitations](https://docs.open-mpi.org/en/v5.0.10/features/ulfm.html).
- [MPIX_Comm_revoke](https://docs.open-mpi.org/en/v5.0.10/man-openmpi/man3/MPIX_Comm_revoke.3.html).
- [MPIX_Comm_shrink](https://docs.open-mpi.org/en/v5.0.10/man-openmpi/man3/MPIX_Comm_shrink.3.html).
- [MPI layered acceptance methodology](/writing/mpi-layered-test-methodology/).
- [Slurm checkpoint and requeue contract](/writing/slurm-checkpoint-signals-requeue-contract/).
- [Infrastructure guides](/infrastructure/).
