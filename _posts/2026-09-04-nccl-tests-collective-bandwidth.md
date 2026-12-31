---
title: "nccl-tests: bus bandwidth, and the one column worth reading"
date: 2026-09-04
last_modified_at: "2026-12-31"
category: Benchmarking
tags: [NCCL, GPU, Collectives, GPUDirect]
summary: >-
  Two of the columns nccl-tests prints look like bandwidth. Only one of them is
  comparable across job sizes, and picking the wrong one is how a healthy
  cluster gets declared broken.
seo_title: "NCCL Tests: Collective Bandwidth and busbw Interpretation"
description: "Interpret nccl-tests results using algorithm and bus bandwidth, topology and workload size when evaluating NVIDIA GPU collective performance."
---

Distributed training spends a large share of its wall clock inside collective
operations. In data-parallel training the dominant one is an all-reduce over the
gradients, once per step, sized by the model. If that collective is slower than
the hardware allows, every step is slower, and no amount of framework tuning
recovers it.

`nccl-tests` from NVIDIA is how you measure that path on its own, with no model
and no framework in the way.

## Building it

Build against MPI if you intend to run across more than one node, which is the
only interesting case:

{% include terminal-figure.html key="nccl-tests-collective-bandwidth" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the build commands</summary>

```bash
git clone https://github.com/NVIDIA/nccl-tests
cd nccl-tests
make MPI=1 MPI_HOME=/opt/openmpi CUDA_HOME=/usr/local/cuda
```

</details>

That produces one binary per collective: `all_reduce_perf`,
`all_gather_perf`, `reduce_scatter_perf`, `broadcast_perf`, `alltoall_perf`,
`sendrecv_perf` and a few others. Start with all-reduce, because it is what
training actually does.

```bash
mpirun -np 16 -map-by ppr:8:node \
  ./build/all_reduce_perf -b 8 -e 8G -f 2 -g 1 -w 5 -n 20
```

One rank per GPU, `-g 1`. The sweep runs from 8 bytes to 8 GB doubling each
step, with five warmup iterations discarded and twenty timed. Warmup is not
optional: the first call pays for buffer registration and connection setup, and
including it drags the small-message numbers into nonsense.

## The two bandwidth columns

The output has, for both out-of-place and in-place variants, a time, an
`algbw`, a `busbw` and a correctness count.

**`algbw`** is algorithm bandwidth. It is simply the message size divided by the
elapsed time. It answers "how fast did my data get processed," and it is the
number that looks intuitive.

**`busbw`** is bus bandwidth. It is `algbw` scaled by a factor that accounts for
how much traffic the collective genuinely has to move across the interconnect,
given the number of ranks. For a ring all-reduce, each byte has to traverse the
ring twice, once in the reduce-scatter phase and once in the all-gather phase,
and each rank ends up sending `(n-1)/n` of the buffer in each phase:

```
all-reduce         busbw = algbw × 2(n-1)/n
all-gather         busbw = algbw × (n-1)/n
reduce-scatter     busbw = algbw × (n-1)/n
all-to-all         busbw = algbw × (n-1)/n
broadcast, reduce  busbw = algbw
```

The correction normalizes collective traffic by rank count. It does not measure a particular NIC, switch port or GPU link. A topology change, an altered transport or a different algorithm can move both bandwidth columns. Use the reported time to evaluate the workload and compare the normalized number with independently observed counters when diagnosing a path.

**Where the factor comes from.** NVIDIA's own [performance notes for nccl-tests](https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md) derive it without assuming a ring. Summing `n` buffers and delivering the result to all `n` ranks takes `n-1` additions and `n` assignments per element, and all but at most one of those steps crosses from one rank to another, which makes `2(n-1)` transfers. With `n` ranks that each have bandwidth `B` to the outside, the best possible time for a buffer of size `S` is `S × 2(n-1) / (n × B)`. Solve that for `B` and you have `busbw`. The notes say the result holds for ring, tree or any other algorithm built from point-to-point transfers.

<figure class="lab-figure"><img src="/assets/diagrams/nccl-tests-collective-bandwidth.svg" alt="Bar chart of all-reduce algbw as a percentage of busbw at 2, 4, 8, 16 and 64 ranks, falling from 100 to 51 percent under a flat busbw line." width="960" height="420" loading="lazy" decoding="async"><figcaption><strong>Same hardware, more ranks.</strong> The accent line is busbw, which should not move; the gray bars are the algbw that the same run reports at each rank count.</figcaption></figure>

<div class="note" markdown="1">
Keep elapsed time, correctness and `busbw` together. A stable normalized number is useful for comparison on a fixed test cell. Verify the selected transport and expected physical lanes before using it to characterize the fabric.
</div>

## Reading the sweep

The curve has two regimes and the transition tells you where your model sits.

At **small sizes** the result is latency-bound. Time is nearly flat as size
increases, so bandwidth rises roughly linearly. What you are measuring is the
fixed cost of a collective: kernel launch, synchronization, and the depth of the
communication pattern. NCCL uses tree algorithms here specifically because tree
latency grows logarithmically with rank count while ring latency grows linearly.

At **large sizes** the result is bandwidth-bound and `busbw` flattens into a
plateau. That plateau is the number to record and to compare against what the
links should deliver.

Work out where your gradient all-reduce lands. For a bucketed data-parallel
setup, the bucket size is the message size, and it is frequently in the region
where neither regime dominates cleanly. Moving the bucket size is a real tuning
knob, and this sweep tells you which direction to move it.

## Build a workload-matched acceptance matrix

Collect collective type, message-size distribution and rank placement from the intended application before writing pass criteria. Define cells for each relevant collective, small and large messages, and intra-node versus inter-node placements. Pin the software build, GPU and NIC placement, data type, rank count, clock policy, and cold or warm session for each comparison. Start with repeated low-impact runs on an approved staging allocation.

Record the correctness count, negotiated transport, actual per-link counters, and the distribution of elapsed time across repeats. For sustained workloads, also measure application step time with representative co-traffic. A cell dominated by latency and one dominated by throughput need separate thresholds. A regression in a high-frequency cell can cancel a win on the biggest messages.

The [Moodist preprint](https://arxiv.org/abs/2612.45769) illustrates the value of this matrix. Its authors report a 1 MiB two-rack AllReduce improvement while several large NVL72 AllGather and ReduceScatter cells were near parity with their NCCL baseline. Those are results for the documented hardware, controls and message sizes. See the [research evidence and conditions](/signal/2026-12-28/#research-frontiers-moodist-gpu-collectives-as-cpu-driven-compiled-plans). This acceptance matrix is a planning recommendation. No new hardware measurements were performed for this update.

## When the plateau is too low

The plateau being well below what the hardware should do almost always comes
down to one of a short list.

**NCCL chose the wrong interface.** On a node with a management NIC and several
fabric adapters, NCCL can select the wrong one. Verify rather than assume:

```bash
NCCL_DEBUG=INFO NCCL_DEBUG_SUBSYS=INIT,NET,GRAPH \
  mpirun -np 16 -map-by ppr:8:node ./build/all_reduce_perf -b 1G -e 1G -n 20
```

The output names each adapter it selected and prints the rings it constructed.
If it is using a socket transport where you expected InfiniBand, that is your
answer. `NCCL_IB_HCA` and `NCCL_SOCKET_IFNAME` constrain the choice.

**GPUDirect RDMA is not engaged.** Without it, every message stages through a
host bounce buffer. The `INIT` log says whether GDR is in use per device.
`NCCL_NET_GDR_LEVEL` controls how aggressively it is applied relative to PCIe
topology distance.

**PCIe ACS is enabled.** Access Control Services forces peer-to-peer transfers
up through the root complex instead of across the switch, which quietly destroys
intra-node bandwidth. It is a BIOS or `setpci` change, and it is worth checking
on every new node type.

**The topology is not what you think.** `NCCL_TOPO_DUMP_FILE` writes out the
topology NCCL detected. Compare it against `nvidia-smi topo -m` and against how
the machine is actually cabled. Ring construction is only as good as the
topology discovery underneath it.

## Correctness is a column too

The `#wrong` column exists for a reason. Run with `-c 1` at least occasionally.
A collective that returns wrong values under load is a hardware or driver fault,
and it is a much more serious finding than a disappointing bandwidth plateau. It
is also the kind of thing that shows up in a training run as a loss curve that
diverges for no apparent reason, days later, after a great deal of compute has
been spent.

## What to do with the result

Record the `busbw` plateau, the message size where the curve leaves the
latency-bound regime, the rank count, and the driver, NCCL and firmware
versions. Re-run it after every driver update and every firmware change.

A collective slowdown may first appear as a small increase in training step time, with no error in the logs. Comparing the saved curves after a driver or firmware change can reveal it before it affects many long runs.

Connect the collective baseline to application scaling, reliability and acceptance using the [GPU benchmarking and troubleshooting guide](/guides/gpu-benchmarking/#communication).
