---
title: "PyTorch DataLoader bottlenecks on HPC GPU clusters"
category: AI Infrastructure
tags: ["PyTorch", "DataLoader", "GPU Training", "Parallel Storage"]
summary: "Diagnose slow PyTorch data loading on HPC clusters with per-rank timing, worker sweeps, storage checks, and reproducible GPU throughput measurements."
date: "2026-06-12"
featured: true
last_reviewed: "2026-10-18"
series: "HPC and AI infrastructure engineering"
seo_title: "PyTorch DataLoader Bottlenecks on HPC GPU Clusters"
description: "Diagnose slow PyTorch data loading with per-rank timing, worker sweeps and storage checks, then compare reproducible GPU training throughput."
---

Before adding GPUs to a slow training job, measure how long each step waits for a batch. The delay may be in storage, CPU preprocessing or transfer to the device, while the model itself runs quickly.

Use representative data and the documentation for the installed PyTorch release. The comparisons below are diagnostic experiments, not reported benchmark results.

## Separate the input pipeline from model execution

Start with three runs using the same model, batch size, precision and device placement:

1. Reuse a prepared batch already on the GPU. This estimates the model execution ceiling for that batch shape.
2. Reuse prepared batches in host memory. This introduces host-to-device transfer.
3. Read and transform the real dataset. This introduces filesystem access, decoding, augmentation and worker coordination.

The gaps identify where to investigate; they are not additive costs because stages can overlap. Keep the real run long enough to expose cache exhaustion and periodic stalls. Record warmup separately.

<figure class="lab-figure"><img src="/assets/diagrams/pytorch-dataloader-bottlenecks-hpc-gpu-training.svg" alt="Three diagnostic runs side by side: run 1 exercises only model execution, run 2 adds the host-to-device copy, and run 3 adds filesystem access, decoding, augmentation and worker coordination." width="960" height="400" loading="lazy" decoding="async"><figcaption><strong>What each run adds.</strong> Compare adjacent rows; the highlighted box is the only thing that changed between them.</figcaption></figure>

PyTorch's [performance tuning guide](https://docs.pytorch.org/tutorials/recipes/recipes/tuning_guide) documents worker subprocesses and pinned memory as ways to overlap preparation and transfers. Neither guarantees that your workload gets faster.

## Measure batch wait and step time correctly

Time how long the training process waits for the next batch and compare it with end-to-end step time. CUDA operations are asynchronous, so CPU timing around a model call alone does not measure completed GPU work. Use a profiler or CUDA events for GPU regions. For a short diagnostic measurement, synchronize at the boundaries; avoid leaving forced synchronization in the production loop because it changes overlap.

Report median and tail latency, not only the mean. Periodic long waits can dominate time to solution even when most batches arrive promptly. Use the [PyTorch profiler](https://docs.pytorch.org/docs/stable/profiler.html) to inspect CPU activity, GPU work and transfers together.

In distributed training, collect timings per rank. One process that receives batches late can hold up the others at synchronization. A healthy aggregate storage rate can coexist with one slow reader.

## Tune workers within the Slurm CPU allocation

Sweep a small set of worker counts while holding everything else fixed. Count workers across every training process on the node: eight ranks with four workers each create 32 loader workers, in addition to the ranks and any library threads.

Check the CPU allocation, affinity and actual CPU use before increasing concurrency. More workers can increase context switching, memory consumption and pressure on shared storage. Limit nested numerical-library threading when it competes with the loader, then measure again.

### Try it on your own system

Inside the job's allocation, compare the CPUs the node has with the CPUs this process is allowed to run on:

```bash
python3 -c "import os; print(os.cpu_count(), len(os.sched_getaffinity(0)))"
```

On a two-CPU test VM, with the process pinned to one CPU by `taskset -c 0`, this printed:

```
2 1
```

The first number is the whole machine. The second is what the process can use, and it is the smaller one whenever Slurm confines the job with CPU affinity or a cpuset. A worker count derived from `os.cpu_count()` oversubscribes such a job. Divide the second number among the ranks on the node before choosing `num_workers`.

The [DataLoader reference](https://docs.pytorch.org/docs/stable/data.html) explains worker count, prefetching, persistent workers and memory pinning. Test these options individually. Persistent workers may reduce epoch startup overhead, but worker state and random-seed behavior still need attention. Prefetch depth consumes memory; it is a buffer, not additional storage bandwidth.

## Distinguish metadata pressure from bandwidth

A dataset containing many small files can stress metadata and file-open operations while moving relatively few bytes. A sequential read test does not reproduce that workload.

Compare representative access patterns: file sizes, randomization, number of readers, transforms, and cache state. Observe storage latency and metadata activity alongside throughput. If changing the data layout is feasible, evaluate a sharded format with the same samples and shuffle semantics. Larger shards can reduce file-open overhead, but shard assignment and shuffle quality become part of the experiment.

Node-local staging is another experiment. Include staging time in the result and verify capacity, cleanup and data-access policy. A faster training loop that first copies the entire dataset may take longer for a short job.

## Check pinned memory and host-to-device overlap

Pinned host memory can support faster transfers and asynchronous copies, but it occupies host RAM. Combine it with transfer behavior that actually allows overlap, and inspect the timeline rather than assuming an option enabled it.

Watch host memory and shared-memory use, especially in containers and multi-worker jobs. A worker failure or memory limit can look like an intermittent input stall. Keep a simple single-worker configuration available for diagnosis.

## Publish a reproducible result

Record samples or useful tokens per second, step-time distribution, batch wait per rank, worker count per rank, CPU allocation, host memory, dataset layout, cache conditions and software versions. Include startup and staging costs when reporting job completion time.

Compare wall-clock time for the same samples and training semantics after each change. A higher GPU busy percentage is encouraging only if the training work finishes sooner.

Continue with [GPU utilization and model FLOPs utilization](/writing/reading-gpu-utilization-mfu-honestly/), [IOR and mdtest storage benchmarking](/writing/ior-mdtest-parallel-storage/), and [Slurm efficiency accounting](/writing/slurm-efficiency-accounting-traps/).

Related engineering method: [Prove pinned-memory transfer rings do not recycle in-flight GPU data](/writing/pytorch-pinned-transfer-ring-generation-acceptance/).
