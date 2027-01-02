---
layout: post
title: "NumPy random streams: make HPC ensembles replayable after rescheduling"
seo_title: "NumPy SeedSequence: Reproducible HPC and Monte Carlo Random Streams"
description: "Assign random streams to scientific work IDs instead of worker ranks, validate replay after repartitioning, and prevent duplicate Monte Carlo contributions."
summary: "Test deterministic per-task random stream assignment before scaling an ensemble across job arrays, retries and changing worker counts."
date: '2027-01-01T10:26:00-05:00'
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/numpy-seedsequence-hpc-ensemble-replay/
tags: [NumPy, Python, Monte Carlo, HPC, Reproducibility, Job Arrays]
content_type: How-to
domain: HPC application performance
application: NumPy
app_family: scientific-computing
---

A Monte Carlo ensemble has an unusual placement problem: a rank can move to another node without changing its scientific workload, but a random stream derived from the rank may then change the experiment. A shared seed copied into every worker can also create correlated or identical replicas. If the campaign is reduced after retries without validating work identity, an apparently successful increase in throughput may be counting the same scientific sample twice.

NumPy 2.3 documents [parallel random number generation](https://numpy.org/doc/2.3/reference/random/parallel.html) using seed sequences to initialize independent streams with very high probability. It supports mixing integer identifiers with a root seed. This guide uses that mechanism with the explicit PCG64 bit generator and permanent work IDs, not the current rank. The fixture ran with NumPy 2.3.5 on a local CPU; it models rank reassignment, not actual MPI communication, randomness-quality certification or cluster performance.

## Identify the work before assigning CPU resources

Define a deterministic mapping between a scientific replicate and a nonnegative integer work ID. A particular initial-condition index, parameter-set index, replicate and algorithm version should retain the same identity when a job migrates or changes size. Establish a namespace for different scientific runs. Record the root seed, mapping scheme, bit generator, NumPy release, distribution calls and draw counts. For a new study where a seed does not already exist, use a high-entropy root seed and store it in the reproducibility manifest.

One immutable root seed plus unique IDs permits task-level recomputation. Changing a worker count changes only assignment. If the experiment's work unit changes (different batch size or grouping changes the draws), create a new mapping version rather than claiming that the old stream identity remains equivalent.

| Scientific unit | Stable key | Execution detail not included in the seed |
|---|---|---|
| Parameter sweep | Parameter table row and replicate index | Node hostname |
| Independent replica | Simulation ID | MPI rank or Slurm job ID |
| Retry | Original task ID | Retry count |
| New statistical study | New root seed and mapping version | Job submission time |

When using integer lists to seed NumPy, establish a single documented scheme including the order of identifiers. Do not casually mix a separate spawning scheme into that namespace. The documentation explains collision probabilities and position-sensitive seed mixing; independence is probabilistic, not mathematical proof of non-overlap.

## A local replay and collision-smoke test

Save as `rng_gate.py`. It uses eight task IDs and deterministic synthetic data. The array is canonicalized to little-endian unsigned 32-bit integers before hashing, so machine byte order does not change the fingerprint. Only hashes are compared. For real studies, a digest is an integrity check, not a statistical-quality test.
 
```python
import hashlib
import numpy as np
from numpy.random import Generator, PCG64, SeedSequence

ROOT=0x937fa117ad99c9664dee54a35d4b2bc1 # synthetic test seed
N=1024
TASKS=tuple(range(8))

def digest(task_id):
    rng=Generator(PCG64(SeedSequence([task_id, ROOT])))
    draws=rng.integers(0, 2**32, size=N, dtype=np.uint32)
    return hashlib.sha256(draws.astype("<u4").tobytes()).hexdigest()

def simulate(workers):
    # Model worker assignment without launching MPI.
    return {i:digest(i) for rank in range(workers)
            for i in TASKS[rank::workers]}

one=simulate(1)
three=simulate(3)
assert one == three
assert len(set(one.values())) == len(TASKS)
assert digest(5)==one[5]
assert set(three)==set(TASKS)
print(f"NumPy {np.__version__}; tasks={len(TASKS)}; draws/task={N}")
print("1-to-3 worker reassignment: PASS")
print("unique task fingerprints and retry: PASS")
```

Executed locally with Python 3.12.16 and NumPy 2.3.5:

```console
$ python rng_gate.py
NumPy 2.3.5; tasks=8; draws/task=1024
1-to-3 worker reassignment: PASS
unique task fingerprints and retry: PASS
```

The result checks an intentionally small set. It does not establish that independent streams can never collide, certify a distribution, or show network scalability. The complete output of each task can still change if its numerical kernels, draw count, floating-point reduction order or dependency release changes. NumPy's [random compatibility policy](https://numpy.org/doc/2.3/reference/random/compatibility.html) specifies conditions for stream reproducibility; retain the actual environment rather than inferring cross-version bitwise identity.

## Scale out without changing the experiment

Start in a reserved compute allocation using a small public or synthetic parameter table. Test one worker, then two workers, then an irregular worker count. In an MPI implementation, global work IDs are assigned to workers via the scheduler or work queue; each process initializes a generator for the task it receives. In a Slurm array, the array index can represent the work ID if the index-to-parameter manifest remains unchanged. Never use a process's rank alone when repartitioning is allowed.

Record completed task IDs, attempt IDs, result checksums, and configuration fingerprints separately. Intentionally retry one task in scratch space. Verify that the task digest is reproduced and the aggregation rejects a duplicate ID. When checkpointing a partially completed task, either restart that task at its original generator initialization or record the generator state and precise simulation checkpoint together. A checkpoint of the generator alone cannot reconstruct the physical state of the simulation.

Once random streams and replay pass, compare end-to-end valid replica throughput across CPU counts and job layouts. Report queue delay separately; count only unique validated scientific results toward core-hour or GPU-hour efficiency. For asynchronous reductions, compare the aggregate against a reproducible reference with a scientifically justified tolerance; task-level replay does not force an identical accumulation order. Preserve baseline inputs, seed manifest and previous executable until the replacement passes.

Related: [mpi4py rank binding and reduction validation](/writing/mpi4py-rank-binding-reduction-validation/), [Numba race correctness](/writing/numba-prange-race-correctness-thread-scaling/), and the [scientific computing application collection](/applications/scientific-computing/).

**Related acceptance guide:** [Preserving a coupled Sobol quadrature design across retries](/writing/scipy-sobol-block-replay-ensemble-acceptance/).

Related engineering method: [SciPy bootstrap: preserve paired observations across resampling workers](/writing/scipy-paired-bootstrap-resampling-admission/).
