---
layout: post
title: "Benchmark MATLAB GPU compute and data transfers separately"
seo_title: "MATLAB GPU Benchmarking: gputimeit, Transfer Cost and Accuracy"
description: "Measure MATLAB GPU matrix multiplication with gputimeit, compare end-to-end transfers and CPU execution, and validate numerical results before offloading."
summary: "A reproducible GPU staging workflow isolates resident computation, boundary transfers and numerical error."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/matlab-gpu-transfer-compute-benchmark/
tags: [MATLAB, GPU, Accelerator, Benchmarking, Performance]
content_type: How-to
domain: HPC application performance
application: MATLAB
app_family: scientific-computing
---

A matrix operation can finish quickly when its inputs already reside in accelerator memory. The application may still spend most of its wall time moving intermediate results across the host interconnect. For a MATLAB workflow, a useful GPU acceptance test measures three operating points with identical inputs: CPU computation, GPU computation with pre-positioned data, and GPU computation with the actual host-to-device boundary.

MathWorks documents GPU-enabled array operations, asynchronous execution and timing in its [R2026b GPU performance guide](https://www.mathworks.com/help/parallel-computing/measure-and-improve-gpu-performance.html). The staging procedure requires a compatible GPU, MATLAB and Parallel Computing Toolbox. No MATLAB or GPU timings were executed for this article. The script produces the measurements on the operator's allocated accelerator.

## 1. Reserve the complete experiment

Run inside an approved GPU job on an isolated compute host, with the CPU allocation recorded. Pin the MATLAB release, driver, accelerator model, CPU model, GPU assignment and input precision. Note whether a full device or partition is visible, whether memory is shared and whether other users can contend for the bus. Record the GPU memory reported by `gpuDevice`. Avoid treating a full GPU and a hardware partition as comparable configurations.

The fixture uses square matrices in single precision. Two 1,024-by-1,024 single-precision inputs and one output require 12 MiB of raw array space, before runtime overhead, device context, libraries and temporary buffers. This is a small reproducibility check. Increase matrix size only after confirming memory headroom and recording the allowed wall time. Use application shapes, precision and numerical tolerances in the final acceptance test.

## 2. Compare the timing boundaries

Save the function as `matlab_gpu_trial.m`. The host and accelerator paths consume identical inputs. GPU data is uploaded before the resident-compute measurement. The transfer-inclusive measurement begins with host arrays and ends with a host result. MATLAB's `gputimeit` accounts for asynchronous completion on the GPU, while `timeit` on the host-returning function includes transfers and result availability.

```matlab
function matlab_gpu_trial(n)
assert(n > 0 && n <= 4096 && n == floor(n));
d = gpuDevice;
disp(d);
rng(104);
A = rand(n,"single");
B = rand(n,"single");
cpu = A*B;
Ag = gpuArray(A);
Bg = gpuArray(B);
gpu = gather(Ag*Bg);
assert(all(isfinite(gpu),"all"));
errorRatio = norm(double(gpu)-double(cpu),"fro") / ...
    max(norm(double(cpu),"fro"),realmin);
assert(errorRatio < 1e-4);

wait(d);
cpuSeconds = timeit(@() A*B);
residentSeconds = gputimeit(@() Ag*Bg);
wait(d);
boundarySeconds = timeit(@() gather(gpuArray(A)*gpuArray(B)));
fprintf("n=%d relative_error=%.6g\n",n,errorRatio);
fprintf("cpu=%.6f resident=%.6f boundary=%.6f\n", ...
    cpuSeconds,residentSeconds,boundarySeconds);
end
```

```bash
matlab -batch "matlab_gpu_trial(1024)"
```

Preserve the full terminal record with release and architecture information. The boundary path includes allocation as well as transfer and compute. Subtracting the resident time from the boundary time gives a composite estimate of additional work, rather than an isolated measurement of PCIe bandwidth. Measure direction-specific transfers separately if evaluating PCIe or NVLink. The helper functions repeatedly execute the operation. For long simulations, use phase timers around actual iterations with explicit device synchronization where needed.

## 3. Turn the fixture into a workflow benchmark

Replace the synthetic matrix multiplication with the stage that limits the real application. Test one case in which inputs remain on the GPU over the expected number of iterations and one that returns every required output to the host. Keep preprocessing, numerical type and output usage fixed. The mathematical algorithm may choose a different device implementation, so check scientifically meaningful results as well as norms. The fixture threshold is illustrative of its own generated well-behaved inputs and is not a general floating-point guarantee.

If the end-to-end GPU time is slower while the resident GPU operation is fast, inspect transfer boundaries and the opportunity to batch work or keep intermediates as `gpuArray` values. Some functions or I/O paths require host data. Move only those values needed by downstream processing. Compare the recorded output shape and data type after each change.

For architecture decisions, report accepted cases per node-hour and peak host/device memory. A faster accelerator operating point might require more CPU work or communication. A successful GPU trial should also show stable behavior when the full input sequence runs, including memory reuse, checkpoint generation and retrieval of results. Keep the CPU path available for unsupported or numerically failing stages, and validate it before selecting it as the fallback.

## Primary references

- [MathWorks, Measure and Improve GPU Performance](https://www.mathworks.com/help/parallel-computing/measure-and-improve-gpu-performance.html)
- [MathWorks, gputimeit reference](https://www.mathworks.com/help/parallel-computing/gputimeit.html)
- [MathWorks, Run MATLAB Functions on a GPU](https://www.mathworks.com/help/parallel-computing/run-matlab-functions-on-a-gpu.html)

Related engineering method: [MATLAB pagemtimes: qualify complex Gram matrices and page identity](/writing/matlab-pagemtimes-complex-page-identity-qualification/).
