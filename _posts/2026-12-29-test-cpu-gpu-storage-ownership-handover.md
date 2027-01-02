---
layout: post
title: "Test checkpoint handovers when CPU and GPU paths share storage"
seo_title: "GPU Checkpoint Storage Acceptance: Test CPU and GPU Handover"
description: "Wirewalk Analysis proposes checkpoint acceptance tests for visibility, durability, restart and latency when CPU and GPU storage paths meet."
summary: "A fast checkpoint write is useful after the intended reader can identify and restore the committed generation. Test that contract during mixed CPU and GPU I/O."
date: "2026-12-29T08:03:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/test-cpu-gpu-storage-ownership-handover/
tags: [HPC, GPU, NVMe, Storage, Benchmarking, Checkpointing]
content_type: Opinion
domain: GPU and storage commissioning
---

**Opinion.** If CPU and accelerator writers share a storage service, make the handover between paths an acceptance test. The rate of completed writes matters. So does the first moment at which a reader can select the intended generation, verify it, and resume useful work. Measure that interval under the host I/O that the cluster will actually carry.

## What the CGIO paper establishes

The [CGIO preprint](https://arxiv.org/abs/2612.42535), covered in [Research Frontiers](/signal/2026-12-28/#research-frontiers-cgio-coexistence-of-cpu-and-gpu-initiated-i-o-on-a-single-nvme-namespace), studies a host NVMe path and a GPU-initiated path sharing a namespace. Its prototype coordinates write ownership and read visibility. In the authors' test, 275 steady-state handovers succeeded on an L40S initiator and an SPDK target exporting one 3.84 TB namespace via RDMA on 100 Gb/s InfiniBand. The paper describes a 4 KB managed range for the ordinary configuration. Median handover latency was 0.883 ms from host to GPU and 1.436 ms in the reverse direction. The first handover after process start took 7.6 seconds, dominated by registration. That cold result is important for restart planning.

The authors separately report 7.8× faster GPT-2 checkpoint writes versus their host-mediated torch.save path. The direct path wrote a flattened GPU buffer, and the baseline spent substantial time serializing. The paper checked read-back bytes in that experiment. A procurement test should also measure whole-checkpoint publication and application restart. The study used one target and its results have not been independently reproduced here.

CGIO uses a research prototype. It is separate from NVIDIA’s cuFile interface. The [NVIDIA GPUDirect Storage overview](https://docs.nvidia.com/gpudirect-storage/overview-guide/index.html) describes how a supported direct DMA path can avoid a CPU bounce buffer. Transport selection and write coordination are distinct properties. A vendor can meet the direct-path requirement while leaving the application responsible for checkpoint publication, recovery and fencing.

## Define the checkpoint the reader can use

Specify the application-visible contract before selecting the benchmark. A generation has a unique identity, an expected artifact set and a completion record. The completion record is published only after the required artifacts satisfy the stack's documented durability guarantee. On restart, the reader validates the identity and complete set before loading. If a publication is interrupted, the previous committed generation remains the recovery candidate.

Which interface supplies these properties varies by application and storage system. Shared visibility through a filesystem and direct access to a raw namespace require different coordination. Use the supported topology and APIs for the candidate. Keep any shared-writer exercise limited to operator-authorized, disposable test storage.

## Commission with the other storage traffic present

1. **Run each path alone.** With identical logical state and a fixed cache procedure, record checkpoint bytes, serialization time, transport time, publication time, and time until a separate authorized reader verifies the new generation. Confirm the requested direct path and log any fallback.
2. **Run the paths together.** Add representative CPU-side reads, metadata traffic or writes to disjoint objects. Record application step stalls, checkpoint completion and host-reader tail latency. Preserve the request sizes, queue depths, target tier, CPU affinity and fabric placement.
3. **Rehearse a supported handover and interruption in staging.** Start with a committed generation, switch the supported writer path, and validate the new generation from a separate process. In a separate run, interrupt an uncommitted attempt via the application's documented test procedure. Verify the intact previous generation and check restart behavior after service restoration. Include a cold session as well as established connections.
4. **Restore with the supported reader.** Check artifact completeness, actual load, and progress to a known next step. Track mismatches, missing artifacts, stale generations and duplicate publication explicitly. Set an acceptance bound for recovery time and tolerated lost work before running the test.

Use the [mixed-path acceptance worksheet](/assets/lab-tools/mixed-path-checkpoint-acceptance.csv) to capture separate outcomes and evidence references. It is a test plan. The [direct-path validation guide](/writing/gpudirect-storage-direct-path-validation/) explains how to establish which path the bytes took, and the [storage performance guide](/guides/storage-performance/) covers workload and cache controls.

For a related host-side concurrency study with measured CPU replay but modeled media throughput, see [RefillIO in Wirewalk Signal](/signal/2026-12-28/#research-frontiers-refillio-separates-host-completion-capacity-from-high-bandwidth-flash-read-concurrency).
