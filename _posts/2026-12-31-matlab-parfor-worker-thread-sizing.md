---
layout: post
title: "Size MATLAB parfor workers and BLAS threads for HPC jobs"
seo_title: "MATLAB parfor HPC Optimization: Worker and Thread Sizing"
description: "Benchmark MATLAB process pools at fixed CPU budgets, validate parfor results, and choose a worker and computational-thread layout for Slurm or cluster profiles."
summary: "Choose process-pool geometry using matched workload timing, memory headroom and correctness checks."
date: "2026-12-31T12:35:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/matlab-parfor-worker-thread-sizing/
tags: [MATLAB, HPC, Slurm, CPU, NUMA, Benchmarking]
content_type: How-to
domain: HPC application performance
application: MATLAB
app_family: scientific-computing
---

MATLAB parallel pool workers execute independent iterations of a `parfor` loop. Each process can also invoke numerically intensive routines that use multiple computational threads. Choosing the worker count by itself leaves an important part of the CPU budget unspecified. A large pool of workers can increase memory demand and contention while delivering fewer completed cases per allocated core-hour.

The procedure targets the process-based pool interfaces documented for MATLAB R2026b with Parallel Computing Toolbox. The [MathWorks optimization workflow](https://www.mathworks.com/help/parallel-computing/optimize-parallel-pool-for-multithreaded-computations.html) supports configuring the computational thread count on every worker. The [pool reference](https://www.mathworks.com/help/parallel-computing/parpool.html) distinguishes local process workers, local thread workers and cluster profiles. The commands below are an original staging fixture reviewed against those interfaces. MATLAB execution is pending on a licensed staging system.

## 1. Bound the resource experiment

Request a single compute node and explicit CPU and memory limits. The example reserves a five-core budget for four worker computation cores and one client core. Check the actual allowed CPU mask, physical cores, memory allocation and local profile limits from inside the job. Adjust the budget for client overhead, runtime service threads and other allocated tasks. Do not use a login node or an existing production pool. Larger jobs should account for the number of workers on each host, particularly when remote nodes have unequal allocations.

For fixed problem size, compare one worker with four threads, two workers with two threads each, and four workers with one thread each. This separates loop-level concurrency from the parallelism within the dense operation. Keep the input matrices, solver path, random seed, memory policy and output checks identical. A profile's worker limit may be below the requested count. Confirm the pool's actual size before accepting its timing.

## 2. Run a small deterministic pool trial

Save the function as `pool_trial.m`. Use a dedicated MATLAB batch session for each combination. The fixture explicitly limits the MATLAB client to one computational thread, checks the maximum computation-thread limit on each worker, and includes broadcast data and independent matrix products. These limits do not establish actual CPU affinity or instantaneous thread activity. It records pool setup and warmed compute separately.

```matlab
function pool_trial(workers, threads)
assert(workers >= 1 && threads >= 1);
assert(workers * threads <= 4);
assert(isempty(gcp("nocreate")));
maxNumCompThreads(1);
rng(713);
n = 384;
cases = 16;
A = rand(n);
B = rand(n);
reference = zeros(cases,1);
for i = 1:cases
    reference(i) = norm(A*(B + i/100),"fro");
end

start = tic;
pool = parpool("Processes",workers);
cleanup = onCleanup(@() delete(pool));
assert(pool.NumWorkers == workers);
f = parfevalOnAll(pool,@maxNumCompThreads,0,threads);
fetchOutputs(f);
limits = fetchOutputs(parfevalOnAll(pool,@maxNumCompThreads,1));
if iscell(limits)
    limits = cell2mat(limits);
end
assert(numel(limits) == workers && all(limits == threads));
setup = toc(start);

elapsed = zeros(3,1);
for rep = 1:4
    result = zeros(cases,1);
    start = tic;
    parfor i = 1:cases
        result(i) = norm(A*(B + i/100),"fro");
    end
    sec = toc(start);
    assert(all(abs(result-reference) <= ...
        1e-10*max(1,abs(reference))));
    if rep > 1
        elapsed(rep-1) = sec;
    end
end
fprintf("workers=%d threads=%d setup=%.4f median=%.4f\n", ...
    workers,threads,setup,median(elapsed));
end
```

Run each from the approved MATLAB module or environment in the allocation.

```bash
matlab -batch "pool_trial(1,4)"
matlab -batch "pool_trial(2,2)"
matlab -batch "pool_trial(4,1)"
```

The relative tolerance is a fixture acceptance condition. A real study must choose tolerance using scientific observables. Save each run's MATLAB release, machine type, worker count, CPU affinity, elapsed times and error status. The fixture's setup timer includes worker creation and thread configuration, while the loop timing includes communication and work dispatched to the pool. The first loop is excluded from the warmed median. Measure cold workflow duration separately if users repeatedly launch brief jobs.

## 3. Adapt the winning geometry to cluster scheduling

An application can use a remote pool through a configured cluster profile. MathWorks documents assigning the cluster object's `NumThreads` before creating a pool with that object. Confirm the approved scheduler integration handles worker placement, CPU reservation and memory requests consistently. Merely setting a MATLAB property may leave a third-party scheduler profile requesting the wrong number of CPUs if its submission wrapper ignores that property.

A local process pool may replicate input state and runtime overhead in multiple workers. Compare aggregate job memory usage against allocation and per-node high-water marks. Examine locality when workers on separate NUMA domains read large matrices. A local thread pool can reduce copying for supported operations, but compatibility must be checked for each function and native extension. It is a separate profile requiring its own correctness run.

Select the layout that meets correctness, memory capacity and total job completion requirements. Compare allocated core-seconds per case and startup overhead as well as median loop duration. Keep the known-good cluster profile available and revert job-specific worker settings if memory or outputs regress.

## Primary references

- [MathWorks, Optimize Parallel Pools for Multithreaded Computations](https://www.mathworks.com/help/parallel-computing/optimize-parallel-pool-for-multithreaded-computations.html)
- [MathWorks, Run Code on Parallel Pools](https://www.mathworks.com/help/parallel-computing/run-code-on-parallel-pools.html)
- [MathWorks, parpool reference](https://www.mathworks.com/help/parallel-computing/parpool.html)
- [MathWorks, maxNumCompThreads reference](https://www.mathworks.com/help/matlab/ref/maxnumcompthreads.html)
