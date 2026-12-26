---
title: "HPL: what Linpack actually measures, and what it is good for"
date: 2026-08-19
category: Benchmarking
tags: [HPL, LINPACK, Acceptance]
summary: >-
  HPL is a poor predictor of application performance and an excellent acceptance
  test. Those two statements are both true, and confusing them is how people end
  up tuning the wrong thing.
seo_title: "HPL Benchmarking: Linpack Setup and Result Interpretation"
description: "Interpret HPL Linpack results through problem size, process placement and system limits, and distinguish dense compute performance from other workloads."
---

High Performance Linpack solves a dense system of linear equations using LU factorization with partial pivoting, in double precision across a process grid. Its TOP500 role makes the score familiar, but the most useful local comparison is often the same machine before and after a change.

Use HPL to exercise dense compute and look for regressions. Use application runs and complementary benchmarks to assess workloads that depend more heavily on memory, communication or I/O.

**Where the benchmark came from.** Linpack did not start out as a ranking. According to [Jack Dongarra's Linpack FAQ](https://netlib.org/utk/people/JackDongarra/faq-linpack.html), the first report was an appendix to the 1979 LINPACK Users' Guide: timings for one matrix problem of size 100 on 23 widely used computers, published so that people using the library could estimate how long their own solve would take. Estimating how long a dense solve takes on a given machine is still the job it does best.

## Why it flatters hardware

The work HPL does is `(2/3)N³ + 2N²` floating point operations, and almost all of
it lands in large dense matrix multiplies. That is the single most favorable
operation any processor has: high arithmetic intensity, perfectly predictable
access, and vendor-tuned kernels behind it.

So HPL reaches a high fraction of theoretical peak, and a well-tuned run on
sensible hardware lands in the region of sixty to ninety percent of `Rpeak`.
Very little real scientific code behaves this way. Most applications are limited
by memory bandwidth, sparse or irregular access, latency, or synchronization,
none of which HPL exercises meaningfully.

That is precisely why HPCG was created as a counterweight, and it is why quoting
`Rmax` as a procurement figure of merit for a mixed workload is close to
meaningless.

## The parameters that matter

Everything lives in `HPL.dat`. Most of its knobs are noise; four are not.

| Parameter | What it controls | Practical guidance |
|---|---|---|
| `N` | Problem size | Fill most of aggregate memory, leaving headroom |
| `NB` | Block size | Match the BLAS kernel's preference |
| `P` × `Q` | Process grid | As close to square as possible, with `P` ≤ `Q` |
| `BCAST` | Broadcast algorithm | Try a few; the ring variants usually win at scale |

**Sizing `N`.** The matrix is `N × N` in eight-byte doubles, so memory is
`8N²` bytes plus workspace. Solve for the memory you want to use:

```
N ≈ sqrt( total_bytes × utilization / 8 )
```

Utilization around 0.8 is a reasonable starting point. Push it too high and the
run swaps or the OOM killer intervenes several hours in; too low and you spend
proportionally more time in the parts of the algorithm that do not scale, and
the result understates the machine.

**Choosing `NB`.** This is the blocking factor the factorization uses, and the
right value is whatever the underlying BLAS wants. CPU runs with a tuned library
typically want something in the low hundreds. GPU runs, particularly through a
vendor container, want considerably larger blocks, because the point is to keep
the device busy with big multiplies. Do not carry a CPU value across to a GPU
run and expect it to hold.

**The grid.** `P × Q` must equal the number of MPI ranks. The panel
factorization runs down columns of the grid and the update broadcasts across
rows, so a grid that is far from square puts a disproportionate amount of the
serial-ish work in one dimension. Square, or slightly wider than tall, is the
rule.

<div class="note" markdown="1">
Sizing `N` to fill memory means a full run takes hours. Do your parameter sweeps
at a small `N` where a run takes minutes, find the shape of the answer, then do
one or two large runs to get the real number. People routinely burn a week
tuning at full size.
</div>

### Try it on your own system

This reads `MemTotal`, applies the 0.8 utilization above, and prints the resulting `N`, the operation count, and how long that many operations take at a rate you supply. Set `NODES` to the node count and `GFLOPS` to a rate you expect from the whole job.

```bash
NODES=1 GFLOPS=100
awk -v nodes=$NODES -v r=$GFLOPS '/MemTotal/ {
  n = int(sqrt($2 * 1024 * nodes * 0.8 / 8))
  ops = (2/3) * n^3 + 2 * n^2
  printf "N = %d, %.3g flops, about %.1f minutes at %d GFLOP/s\n", n, ops, ops / (r * 1e9) / 60, r }' /proc/meminfo
```

On a small 8 GB test VM it printed:

```
N = 29005, 1.63e+13 flops, about 2.7 minutes at 100 GFLOP/s
```

Double the memory and `N` grows by about 1.4 times, but the work grows by about 2.8 times. That cube is why sweeps belong at small `N`.

## Where it earns its keep

Run HPL at close to full memory across every node, and you have built a
sustained, uniform, several-hour stress test that touches nearly all of DRAM,
nearly all of the floating point units, and the interconnect between every pair
of ranks. It is the best acceptance test most sites have, and it finds things:

- Nodes that thermally throttle only once the whole rack is hot, which no
  single-node test will reproduce.
- Correctable memory errors that appear only when a large fraction of DRAM is
  touched repeatedly.
- One node whose BIOS profile differs from its siblings, which shows up as the
  whole job running at the speed of that node.
- Links that negotiated at a lower width or rate than expected.
- Power delivery and cooling limits that only appear at full draw.

HPL prints a residual check at the end. Treat a failed residual as a hardware
fault until proven otherwise, because that is usually what it is. A machine that
returns wrong arithmetic under load is a much more urgent finding than a
disappointing `Rmax`.

## Reading the result honestly

`Rmax` is the best rate achieved. `Rpeak` is the theoretical maximum from clock
rate, core count and per-cycle floating point width. Efficiency is the ratio,
and it is the number worth tracking, because it is comparable across time on the
same machine.

A drop in efficiency between two runs of the same configuration is a real
signal. An absolute efficiency number compared against a different site's
machine is mostly a comparison of two vendors' BLAS libraries and two people's
patience with parameter sweeps.

Rerun the same HPL configuration after firmware and driver changes, alongside HPCG and representative applications. The combination shows more about the machine than any one score.
