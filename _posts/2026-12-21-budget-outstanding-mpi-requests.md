---
layout: post
title: "Budget outstanding MPI requests before scaling out"
seo_title: "MPI Scaling: Budget Outstanding Requests in HPC Acceptance Tests"
description: "Wirewalk Analysis argues for testing bounded MPI request windows, communication progress and correctness at target cluster scale."
summary: "A fast fabric cannot compensate for an application that accumulates communication work faster than it completes it."
date: "2026-12-21T08:03:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/budget-outstanding-mpi-requests/
tags: [HPC, Networking, MPI, Benchmarking, Operations]
---

**Opinion.** An HPC acceptance plan should treat unfinished MPI operations as a bounded resource alongside accelerator memory, network ports and storage capacity. Buying a faster fabric without checking application progress can leave the most expensive part of a cluster idle.

A [new power-grid optimization preprint](https://arxiv.org/html/2612.29767v1), covered in [Wirewalk Signal](/signal/2026-12-21/#research-frontiers-frontier-grid-study-caps-unfinished-mpi-requests), provides a useful case. Its authors describe stalls and hangs at 1,024 Frontier nodes and above, which they traced to unfinished nonblocking operations in HiOp. After limiting outstanding operations, their test ran 131,072 subproblems across 8,192 nodes (65,536 GPU ranks) in 1,188 seconds, versus 1,487 seconds at 4,096 nodes. These are the authors' reported results on a synthetic grid workload, not a Wirewalk benchmark or proof that the same bound suits other applications.

## Put a budget on communication work

A request handle can remain active after its nonblocking call returns. Local completion, peer participation and progress are separate questions; a higher line rate does not guarantee that application-level operations retire promptly. Resource pressure depends on message size, peer fan-out and implementation-specific transport and progress behavior.

Define an application-side limit per peer and per rank where appropriate. Maintain buffers until operations complete. Drain requests before reusing them, and preserve matching communication order. A hard cap with no policy for progress can itself deadlock an application: do not wait indefinitely on sends when the matching receives have not been posted.

Instrument active request counts, rates of completion, time-to-drain, memory footprint and rank-to-rank skew. Inspect the distribution across ranks, not just mean bandwidth. A lagging rank can create a long completion tail even when headline fabric utilization looks healthy.

## Make scale a dimension of acceptance

Run the same fixed-size workload at increasing rank counts, then a weak-scaling workload that preserves per-rank demand. Test message sizes across the eager/rendezvous transition, bursty fan-out and application phases with irregular communication. Capture the MPI implementation, version, transport configuration, process placement, rank count and network counters alongside application timing.

Sweep a few candidate limits. A window that is too small can destroy overlap and increase synchronization cost. One that is too large can create resource pressure and excess queueing. The useful setting is the bounded region where the application completes correctly, time-to-solution behaves predictably, and resource use does not grow without control.

## Require observable recovery

Acceptance should include a controlled delayed-peer test and a documented time limit for a job that ceases to make progress. Test that monitoring identifies the affected communication phase rather than merely reporting low utilization. Save configuration, logs and correctness checks for the baseline and the candidate window. Keep the previous application and MPI configuration available until the change is accepted.

The procurement lesson is not to demand the largest possible in-flight request count. Demand stable end-to-end completion at the intended job scale. A modest instrumented correctness baseline is available in [the accompanying MPI request-window guide](/writing/bounded-mpi-request-window/), and the [Open MPI completion API documentation](https://docs.open-mpi.org/en/v5.0.x/man-openmpi/man3/MPI_Waitall.3.html) describes the semantics that such a baseline relies on.
