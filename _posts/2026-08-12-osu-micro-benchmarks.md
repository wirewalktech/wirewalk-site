---
title: "OSU Micro-Benchmarks: measuring the fabric before you blame the application"
date: 2026-08-12
category: Benchmarking
tags: [MPI, InfiniBand, RDMA]
summary: >-
  Point-to-point latency and bandwidth are the first numbers to establish on a
  new cluster, because every distributed result you collect afterwards is built
  on top of them.
seo_title: "OSU Micro-Benchmarks: MPI Latency and Bandwidth Testing"
description: "Use OSU Micro-Benchmarks to measure MPI latency, bandwidth and collective behavior with controlled placement and enough concurrency to test the fabric."
---

When a distributed job slows down, a saved OSU Micro-Benchmarks result can settle whether communication has changed. These small MPI programs from the MVAPICH group at Ohio State measure individual communication patterns without the application's compute and I/O work.

Run them while the machine is known to be healthy and keep the curves. During an incident, use the same placement and software stack to compare the new result with that baseline.

## The two that matter most

`osu_latency` sends a message between two ranks and reports half the round trip
time. `osu_bw` streams a window of messages in one direction and reports
sustained bandwidth. Everything else in the suite is a variation on those two
ideas.

{% include terminal-figure.html key="osu-micro-benchmarks" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
# two ranks, one per node, pinned
mpirun -np 2 -map-by ppr:1:node --bind-to core \
  ./osu_latency
mpirun -np 2 -map-by ppr:1:node --bind-to core \
  ./osu_bw
```

</details>

Both sweep message sizes and print a table. Read them as two different regimes.
Small messages measure the fixed cost of getting a message onto the wire and
back off it: software stack, doorbell, interrupt or polling behavior, and the
switch hop count. Large messages measure how much of the link you can actually
fill. The interesting part is the middle, where the transport switches protocol.

## The eager to rendezvous transition

Below a threshold, MPI implementations send small messages eagerly: the sender
pushes the payload without waiting to hear that the receiver has somewhere to
put it. Above the threshold they switch to rendezvous, where the sender first
exchanges control messages and then the data moves by RDMA directly into the
destination buffer.

<figure class="lab-figure"><img src="/assets/diagrams/osu-micro-benchmarks.svg" alt="Two sequence sketches: an eager send that pushes header and payload in one step, and a rendezvous send that exchanges two control messages before the payload moves by RDMA." width="960" height="460" loading="lazy" decoding="async"><figcaption><strong>Eager against rendezvous.</strong> Left is the one-step path used below the threshold; right is the handshake used above it, with the payload transfer highlighted.</figcaption></figure>

You can see the switch in the `osu_bw` table as a visible discontinuity in the
bandwidth curve. Knowing where it sits on your system is genuinely useful,
because an application whose typical message size lands just above the threshold
will behave very differently from one that lands just below. Both MPICH-derived
and Open MPI stacks let you move that threshold; whether you should is a
question to answer with measurements from your own application, not from a
micro-benchmark.

## Pinning changes the answer

An unpinned two-rank latency test measures the scheduler as much as the network.
If the process migrates to a core on the socket that does not own the HCA, every
message crosses the inter-socket link on the way to the wire.

Always pin, always place one rank per node for the point-to-point tests, and
check which NUMA domain your adapter is attached to:

```bash
cat /sys/class/infiniband/mlx5_0/device/numa_node
lstopo --output-format txt | head -40
```

If that returns a socket your ranks are not running on, fix the placement before
recording anything. This single mistake accounts for a large share of "the
network is slow" reports that turn out not to involve the network.

## Collectives, and why they are a different question

`osu_allreduce`, `osu_alltoall` and `osu_barrier` scale to the full job size and
are much closer to what real applications do. They are also much more sensitive
to noise. One slow node, one core running a stray daemon, one rank waiting on a
filesystem, and the whole collective inherits the delay, because a collective
finishes when its slowest participant finishes.

That sensitivity is the point. A collective benchmark that degrades while
point-to-point stays clean is telling you the problem is not the fabric. It is
jitter, and jitter comes from the operating system, the scheduler, thermal
behavior or a filesystem mount, not from the switch.

<div class="note" markdown="1">
Run the point-to-point tests between several different node pairs, not just the
first two the scheduler hands you. A single bad cable or a port that negotiated
a lower width will only show up when that specific link is on the path, and it
will look like an application problem for weeks.
</div>

## GPU buffers

Recent versions build CUDA-aware variants that take `-d cuda`, which places the
send and receive buffers in device memory instead of host memory:

```bash
mpirun -np 2 -map-by ppr:1:node ./osu_bw -d cuda D D
```

This is worth measuring separately, because the path is different. With
GPUDirect RDMA working, the adapter reads and writes device memory directly.
Without it, every message takes a detour through a host bounce buffer, and you
will see it immediately in the bandwidth number. Comparing `-d cuda` against the
host-memory run is the fastest way to confirm GPUDirect is actually engaged
rather than merely installed.

## What to record

Keep a file in version control with the date, the firmware and driver versions,
the MPI build, the node pair, and the resulting curves. That gives the next investigation a concrete comparison, with the node pair and software versions already recorded.

The next articles in this series work up the stack from here: dense compute with
HPL, memory and network behavior with HPCG, mixed precision with HPL-MxP, and
collectives on GPU clusters with nccl-tests. All of them are easier to interpret
once you know what a single link on your machine can do.
