---
layout: post
title: "Joblib: qualify read-only memory mapping for scientific ensemble workers"
seo_title: "Joblib Memmap Optimization for HPC Ensemble Tasks"
description: "Compare process-based joblib workers with copied arrays and read-only memory mapping, confirm the actual worker input type and validate all scientific reductions."
summary: "Verify whether worker inputs are mapped, control nested thread counts, and distinguish memory duplication from scratch I/O before scaling an ensemble."
date: '2027-01-01T09:05:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/joblib-memmap-scientific-ensemble-workers/
tags: [joblib, Python, NumPy, NUMA, Memory, CPU]
content_type: How-to
domain: HPC application performance
application: joblib
app_family: scientific-computing
---

Parameter ensembles and sensitivity analyses often dispatch independent tasks that touch a large immutable coefficient array. Passing that same array to several Python processes can introduce serialization and private-copy costs. A memory-mapped input can reduce transport overhead on one compute host, but creates a scratch-space and page-placement question. Do not count the number of Python workers as successful parallel scaling.

This procedure uses joblib 1.5.3, NumPy 2.3.5 and Python 3.12.16. The official [Parallel API](https://joblib.readthedocs.io/en/stable/generated/joblib.Parallel.html) describes the array-size threshold, mapping mode and temporary folder. [Parallel configuration](https://joblib.readthedocs.io/en/stable/generated/joblib.parallel_config.html) documents backend and inner-thread controls. These API settings were exercised locally with the installed versions. There are no measured cluster performance results.

## Limit the scope and validate data ownership

Use an approved single-node allocation with two physical cores for the initial process test, a writeable task-owned scratch directory and enough memory for copy and mapped alternatives. Keep the array immutable, return a small independent result for each task and avoid sharing multiple writers. Copy-versus-map comparisons should use the same process backend and task partition. Do not request every CPU on a shared node with an unrestricted worker count.

A mapping threshold applies to arrays passed into workers. It does not imply the result itself is mapped or that the job is distributed across nodes. A pre-existing mapping and a worker-produced array are separate cases. Avoid relying on an unbounded shared temporary directory or assuming that a memory-backed filesystem has extra capacity beyond the allocation.

## Verify the actual representation, not the option alone

Save as `map_gate.py`. The deterministic matrix is above the one-megabyte mapping threshold used in the test. Independent dot products supply a scalar result for each row; the vectorized reference checks the full result sequence. Each worker also reports whether the received object is a NumPy memory map. The temporary directory is created by the fixture and cleaned up after the parallel calls return.

```python
import sys
from tempfile import TemporaryDirectory
import numpy as np
import joblib
from joblib import Parallel, delayed, parallel_config

def reduce_block(x, i):
    row = x[i]
    return i, float(np.dot(row, row)), isinstance(x, np.memmap)

def main():
    mode = sys.argv[1]
    x = np.arange(64*4096, dtype=np.float64).reshape(64,4096)/1024
    expected = np.einsum("ij,ij->i", x, x)
    with TemporaryDirectory() as tmp:
        with parallel_config(backend="loky", n_jobs=2,
                             inner_max_num_threads=1):
            result = Parallel(
                max_nbytes="1M" if mode == "map" else None,
                mmap_mode="r", temp_folder=tmp)(
                    delayed(reduce_block)(x, i) for i in range(len(x)))
    ids, sums, mapped = zip(*result)
    assert list(ids) == list(range(len(x)))
    np.testing.assert_allclose(sums, expected, rtol=1e-12, atol=0)
    assert all(mapped) if mode == "map" else not any(mapped)
    print(f"joblib {joblib.__version__}; mode={mode}; tasks={len(ids)}")
    print(f"worker memmap={all(mapped)}; checksum gate=PASS")

if __name__ == "__main__":
    main()
```

The authoring environment returned the following actual correctness results. The native-library thread settings were held fixed.

```console
$ export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
$ python map_gate.py copy
joblib 1.5.3; mode=copy; tasks=64
worker memmap=False; checksum gate=PASS
$ python map_gate.py map
joblib 1.5.3; mode=map; tasks=64
worker memmap=True; checksum gate=PASS
```

This fixture keeps a fixed worker count and verifies array representation plus outputs. It does not show that mapping is faster. The script maintains a single native-library thread budget per process to avoid confusing nested parallelism with the transport method.

## Measure the tradeoff on the scheduled node

Use the same scientific input for candidate configurations and run independent processes in alternating order. Measure complete elapsed time including worker start, first data access, task processing and result collection. Distinguish repeated batches using an already-started pool from a fresh invocation. Where cgroup telemetry is available from the approved scheduler, record the job-wide memory high-water mark, mapped-file occupancy and page-fault behavior; summing RSS across children can count shared resident pages more than once. Report tasks per second and core-hours per correct ensemble. A map backed by networked scratch rather than local storage may introduce additional filesystem traffic; qualify the actual path without deleting or interfering with other jobs' caches.

In a second run, hold total physical cores fixed and compare worker counts and native-thread limits that fit that allocation. Preserve input ordering and all numerical gates. Multi-socket execution requires measurement of remote memory access and first-touch effects. For multi-node ensembles, use scheduler arrays or a separately validated distributed runtime and explicitly account for inter-node transfers.

Keep a previous copy-based configuration and the same deterministic checksum as rollback. Revert on scratch exhaustion, mapping failure, incorrect outputs or resource-limit violations; do not manually delete active worker mappings. Review [NUMA memory placement](/writing/test-hpc-solver-numa-first-touch-memory-placement/) and the [NumPy/SciPy BLAS limits guide](/writing/numpy-scipy-blas-fixed-solve-benchmark/) for the related placement and native-thread experiments.

Related engineering method: [NumPy memmap: qualify binary layout before mapping large arrays](/writing/numpy-memmap-binary-schema-admission/).
