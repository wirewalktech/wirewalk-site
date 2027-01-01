---
layout: post
title: "Buy validated solver capacity, not GPU memory alone"
seo_title: "GPU CFD Procurement: Validate Solver Capacity, Accuracy and Memory"
description: "Wirewalk Analysis proposes a CFD acceptance test that compares validated problem size, memory headroom and time to solution rather than nominal GPU HBM."
summary: "A solver’s temporary arrays and data movement can determine practical problem size. Test numerical accuracy, measured memory and time to solution before buying more accelerators."
date: "2027-01-01T08:05:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/buy-validated-solver-capacity-not-gpu-memory/
tags: [HPC, CFD, GPUs, Scientific Computing, Benchmarking, Procurement]
content_type: Opinion
domain: Scientific computing and GPU capacity
---

**Opinion.** A procurement specification that starts and ends with GPU memory capacity risks buying more hardware to accommodate an inefficient implementation. A solver is useful only if it produces the required scientific result at the required scale, precision and time to solution. Specify those outcomes before committing to a GPU count.

## A useful result, not a hardware promise

The [JANC CFD preprint](https://arxiv.org/abs/2612.49712) compares a conventional JAX implementation with fused CUDA kernels called through JAX FFI. On a single V100-SXM2 with 16 GiB, the authors report increasing memory efficiency from 7.4% to 62.8% under their definition (a theoretical minimum divided by actual memory use). They report fitting 94.8 million cells and more than a sixfold step speedup. Their 100-million-cell, 10,000-step comparison of 35.9 versus 5.54 GPU-hours is a projection, not a multi-GPU commissioning measurement. The paper reports numerical checks on four physical problems in FP32; it does not establish that another solver, turbulence model, mesh, precision or target architecture will achieve the same gain. See the [Research Frontiers evidence assessment](/signal/2026-12-28/#research-frontiers-cfd-memory-efficiency-separates-solver-capacity-from-hbm-size).

The distinction is crucial for buyers. A mesh may fit in memory until a pressure solve, boundary update or temporary workspace increases the high-water mark. A faster step may not translate into a faster converged result if the solver tolerance, discretization or numerical behavior changes. Neither memory fit nor raw step speed establishes scientific capacity alone.

## Separate the two decisions

First qualify the implementation on a fixed hardware configuration. Choose representative meshes, boundary conditions, solver convergence criteria, precision and a domain-appropriate reference result. Include a small controlled validation case and the largest intended mesh. Hold each physical parameter fixed; identify implementation revisions, compiler/runtime flags and any changes in the arithmetic. Record initialization, warmup, steady steps, the number of steps or iterations needed for convergence, checkpoint overhead, and peak allocated and reserved device memory. Verify conservation, residual behavior and reference error at each scale. Collect failures and out-of-memory events rather than dropping them from the record.

Then compare qualified configurations. A newer or larger-memory device may offer meaningful advantages, including reliability, supported software and bandwidth. Compare each candidate using the same physical case and acceptance tolerances. Add host memory, node count, licensing when applicable, fabric and storage to the cost record. For multi-node work, actually measure strong scaling at the proposed allocation size, including halo exchange and checkpointing; do not extrapolate a single-device memory result into linear scaling.

## Make the purchase criterion observable

Ask each bidder to provide an acceptance matrix with mesh scale, numerical result, peak memory, time to validated solution, wall energy if available, and cost per completed case. Record the configured memory separately from the high-water mark. Set a required headroom threshold for the intended workload and include failure recovery and repeatability. A proposed optimization that fails numerical acceptance does not enter the cost comparison.

In my view, this is better than ranking accelerators by memory size alone: it exposes implementation inefficiency, identifies when a larger-memory device genuinely removes a constraint, and gives scientists a reproducible acceptance artifact. A laboratory should keep a reference implementation and pin each validated build. If an optimized path loses correctness after an update, fall back to the validated version and repeat the acceptance test before restoring it.

For practical procedures, see [HPC application testing and optimization](/applications/), [solver NUMA first-touch testing](/writing/test-hpc-solver-numa-first-touch-memory-placement/) and [OpenFOAM pressure-solver convergence testing](/writing/openfoam-pressure-solver-convergence-cost/). The [GPU benchmarking guide](/guides/gpu-benchmarking/) covers related commissioning methods.
