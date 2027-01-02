---
layout: post
title: "Audit outstanding MPI requests before a scale test"
seo_title: "MPI Request Lifecycle Audit: Track In-Flight Operations and Completions"
description: "A practical MPI scale-test runbook with an executable Python lifecycle auditor, a deterministic fixture, request limits and safe interpretation of progress."
summary: "Check whether nonblocking communication stays within the intended request budget, with a runnable trace auditor and explicit correctness gates."
date: "2026-12-21T08:05:00-05:00"
category: Networking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/bounded-mpi-request-window/
tags: [HPC, Networking, MPI, Benchmarking, Operations]
---

A nonblocking call returning is not the same as the operation completing. Before scaling an application, establish how many unfinished requests it carries per rank and whether those requests drain at the end of each phase. This complements [Wirewalk Analysis on MPI scale acceptance](/writing/budget-outstanding-mpi-requests/) and the [Frontier research coverage](/signal/2026-12-21/#research-frontiers-frontier-grid-study-caps-unfinished-mpi-requests). The goal is to make an application-side control observable rather than mistake aggregate fabric throughput for progress.

## Capture the right events

Use a development allocation or a dedicated test environment. On a duplicate build of the application, record successful nonblocking initiation as a `post` event and successful local completion as a `complete` event. Give each live request an identifier that is stable until it finishes; do not use an address that changes when a request array moves. Record a monotonic timestamp in nanoseconds from each rank's own clock. No inter-rank clock synchronization is needed for this audit.

For Open MPI 5.0, inspect [MPI_Isend](https://docs.open-mpi.org/en/v5.0.x/man-openmpi/man3/MPI_Isend.3.html), [MPI_Irecv](https://docs.open-mpi.org/en/v5.0.x/man-openmpi/man3/MPI_Irecv.3.html), and [MPI_Waitall](https://docs.open-mpi.org/en/v5.0.x/man-openmpi/man3/MPI_Waitall.3.html). A successful Waitall completes active requests in its supplied array; it is not a confirmation that the receiver application consumed the message. With Test variants, record completion only on a positive completion indication. Account for errors, canceled requests, persistent requests and request-free operations separately; this small auditor assumes ordinary successful, nonpersistent request lifetimes.

Avoid collecting full payloads. Write one ordered CSV stream per rank or merge streams while preserving order within each rank. Collect the full lifecycle from before the first post until after the last drain. Logging can perturb performance, so run a separate uninstrumented baseline.

## Run the audit

Download the [Python auditor](/assets/lab-tools/mpi-request-audit.py) and the [deterministic fixture](/assets/lab-tools/mpi-request-fixture.csv) into an unprivileged working directory. The following commands were executed against the fixture with Python 3 in a local editorial workspace on December 21, 2026. Fixture timestamps are deliberately constructed, not measured MPI or network timings.

```console
$ python3 mpi-request-audit.py mpi-request-fixture.csv --cap 2
rank=0 peak=2 completed=2 outstanding=0 max_age_ns=30 PASS
rank=1 peak=1 completed=2 outstanding=0 max_age_ns=16 PASS
$ python3 mpi-request-audit.py mpi-request-fixture.csv --cap 1
rank=0 peak=2 completed=2 outstanding=0 max_age_ns=30 FAIL
rank=1 peak=1 completed=2 outstanding=0 max_age_ns=16 PASS
$ echo $?
1
```

The schema is `rank,request,event,time_ns`. Peak is the high-water mark of posted but not yet recorded as completed requests, including sends and receives. The longest observed lifetime is a diagnostic, not a transport latency benchmark. A drained rank must have zero outstanding handles. Exit 1 identifies a cap violation or undrained requests; exit 2 identifies malformed input. A pass cannot show that omitted or unlogged operations were absent.

<figure class="lab-figure"><img src="/assets/diagrams/bounded-mpi-request-window.svg" alt="Request lifetimes from the fixture drawn as bars on a 0 to 60 nanosecond axis for rank 0 and rank 1." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>The fixture as a timeline.</strong> Count the bars stacked at any instant to get outstanding requests; the shaded span on rank 0 is where two overlap, which is why a cap of 1 fails that rank.</figcaption></figure>

## Introduce a bound without breaking matching

For a symmetric two-peer test, first post a bounded group of matching receive buffers, then post the corresponding sends, then complete the group before buffers are reused. If each rank issues 16 receives and 16 sends, reserve up to 32 request slots per rank. For larger patterns use per-peer and global budgets that preserve progress; a rank must not wait for a send while withholding a receive required by its peer. With nonblocking collectives, every rank must still invoke collectives in the correct order.

Start with a small correctness case whose output is compared with the unmodified application. Exercise a final partial window and uneven workloads. Sweep the limit on the same application input with stable process placement. Keep the application source, MPI version, transport settings, placement, message sizes and the trace with the evidence. Check that the trace high-water mark is consistent with the chosen bound and that all operations are accounted for across both peers.

## Decide whether to promote the change

Measure wall time and phase tail latency independently of the instrumented runs. Compare peak memory, request counts and drain latency at each allocation size. Distinguish application-level outstanding work from NIC queue depth or in-flight packets; a request may complete locally without corresponding remote application progress. If timing improves but correctness or completion degrades, reject the change.

Use a scheduler-enforced time limit in the test allocation, do not test hangs in production, and keep the pre-change executable and configuration so the application can be rolled back after a failed check. The shipped auditor has been exercised with the fixture only. It does not instrument MPI or establish that any particular cluster, request window or network performs well.

Related engineering method: [Qualify partitioned MPI readiness before promising communication overlap](/writing/mpi-partitioned-readiness-generation-qualification/).
