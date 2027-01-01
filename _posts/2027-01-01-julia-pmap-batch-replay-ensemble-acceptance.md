---
layout: post
title: "Julia: qualify distributed pmap batch replay and scientific result identity"
seo_title: "Julia 1.11 Distributed pmap Batch Retry and Ensemble Reproducibility"
description: "Validate Julia pmap worker loading, batch-size changes, per-member random streams, replay-safe outputs and allocation cost for scientific ensembles."
summary: "Establish that every scientific ensemble member appears exactly once with reproducible input and results before tuning distributed task batching."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/julia-pmap-batch-replay-ensemble-acceptance/
tags: [Julia, Distributed Computing, Scientific Computing, Reproducibility, Scheduling]
content_type: How-to
domain: HPC application performance
application: Julia
app_family: scientific-computing
reference_topics: [applications, parallel-programming, reliability, benchmarking, software-environments]
---

Large scientific parameter studies usually have a natural unit of work: one parameter realization, one stochastic trajectory or one solver instance. Julia's distributed processing can execute those units across separate worker processes. Changing `pmap` batch size may reduce per-request overhead, but group failure or retry changes which work is repeated. If the science is keyed to the worker number rather than the member identity, or if a repeated task appends a second result, a seemingly faster ensemble can be scientifically wrong.

This runbook targets Julia 1.11 with its standard-library [Distributed API](https://docs.julialang.org/en/v1.11/stdlib/Distributed/), [distributed-computing manual](https://docs.julialang.org/en/v1.11/manual/distributed-computing/) and [Random reproducibility guidance](https://docs.julialang.org/en/v1.11/stdlib/Random/#Reproducibility), reviewed January 1, 2027. It uses a pure, bounded Monte Carlo fixture for distributed identity testing, not a production solver. Julia was not present in the local validation environment, so the Julia procedure is source-reviewed and unexecuted. A separate Python closure fixture was run locally and is explicitly not Julia runtime evidence.

## Freeze the logical scientific member

Before optimization, write down a roster containing a unique stable member ID, input parameters, input hash, algorithm and seed, together with a run/environment identity. The roster must not depend on execution order, worker ID, number of workers, task scheduling or batch boundaries. Save the exact Julia version and project/manifest plus required artifacts, libraries and relevant numerical precision settings, and make each worker run with that same environment. When the scientific solver relies on threaded BLAS, record its own thread count and placement as well as Julia's task thread count.

Use an independently validated member-level acceptance oracle for numerical correctness. The overall ensemble may also need confidence intervals or conservation tests. Equality on a seed replay is not a substitute for a physically meaningful distribution; a systematic error could reproduce perfectly. Explicit RNG streams are useful for comparing one operational configuration against another. The Julia Random documentation cautions that streams may change with Julia releases; for permanent word-level reproducibility store generated inputs or the exact validated runtime and manifest. Distinct seeds by themselves are also not a proof of independent statistical streams for a general scientific workflow.

Julia workers run in separate memory domains and must have the functions and packages made available. A value defined only on process 1 is not necessarily defined on every worker. Package activation and environment checks must reach each worker, not just produce a plausible driver-side version string.

## Make a bounded replay experiment

This original test uses Julia 1.11 standard libraries only. It calculates an integer count from 2,000 samples per member in a synthetic Monte Carlo approximation to the unit quarter circle. It is not a scientific benchmark or a claim that a particular worker count is faster. Save as `pmap_replay.jl` in an approved scratch directory with the intended Julia project. Explicitly seeded `Xoshiro` instances are created for each member. No worker-specific seed or side effect enters the result.

```julia
using Distributed, Random

@everywhere using Random
@everywhere function sample_member(member::Int)
    rng = Xoshiro(100_000 + member)
    hits = 0
    n = 2_000
    for _ in 1:n
        x = rand(rng)
        y = rand(rng)
        hits += x*x + y*y <= 1.0
    end
    return (id=member, hits=hits, n=n)
end

function canonical(results, ids)
    records = sort(collect(results); by = r -> r.id)
    @assert [r.id for r in records] == sort(ids)
    @assert all(r -> 0 <= r.hits <= r.n && r.n == 2_000, records)
    return records
end

ids = collect(1:32)
serial = canonical(map(sample_member, ids), ids)
batch1 = canonical(pmap(sample_member, ids; batch_size=1), ids)
batch8 = canonical(pmap(sample_member, reverse(ids); batch_size=8), ids)
@assert serial == batch1 == batch8
selected = [3, 12, 31]
replay = canonical(pmap(sample_member, selected; batch_size=2), selected)
@assert replay == [r for r in serial if r.id in selected]

println("member identity and result checks passed")
```

The printed line is part of the proposed assertion script; it is not captured output. In a clean, approved one-node allocation, open Julia with the project environment and for the first experiment request bounded worker and thread counts. A four-worker run means the driver plus four worker processes, not four total processes. This fixture's simple computation uses one thread per process. The following command assumes at least five CPU slots and a local Julia 1.11 environment with the required libraries already installed.

```bash
julia --version
julia --project=. --threads=1 -p 4 pmap_replay.jl
```

The local multiprocessing launch is documented; production multi-node scheduling requires a site-supported cluster manager or approved launcher. Do not let a driver SSH to arbitrary nodes or start workers outside its allocation. Check the active project and executable on actual workers and scheduler CPU/memory allocations before beginning a placement study. Avoid measuring launch plus continuous steady-state work as if they were the same overhead; record each separately.

## Exercise closure and error behavior

The Distributed API specifies that larger `batch_size` values group members into requests and process the elements on the receiving worker using local asynchronous tasks. Async scheduling does not guarantee simultaneous CPU computation on multiple cores. The documented retry behavior can repeat members of a failed batch, and an `on_error` handler can instead return an alternate value. This is important when the payload writes anything beyond its own isolated attempt.

For a first correctness gate keep the payload side-effect-free and leave error handling at its default. Inject a deterministic failure of one selected member in a separate tiny experimental run and confirm that the run is not considered complete even if earlier workers returned valid members. An intentional failing function that always throws should not be retried indefinitely. To test recovery without simulating a real transient, explicitly resubmit the affected roster subset, map the results by scientific ID, detect differences rather than discarding them, and confirm the reassembled result matches the original serial baseline.

An operational pipeline with independently retained partial results needs an idempotent publication boundary. For example, write each attempt to a unique staging result with its input and environment evidence, validate content, then merge accepted records by stable key in a coordinator. If storage commit or acknowledgement fails after a result was written, repeating the member should not append a new scientific observation. Do not count status strings or placeholder numerical zero returned after a failure as valid samples. For intentionally retriable failures configure bounded retry and verify the selected failure classification in staging. An invalid model is not necessarily a transient event.

The following locally executed Python fixture demonstrates result-closure bookkeeping on synthetic data, not Julia `pmap` retry internals. The model allows replay only when outputs agree; a production record must also compare roster and environment hashes.

```python
def close_member_results(expected, rows):
    accepted = {}
    for member, result in rows:
        if member not in expected or (member in accepted
                                      and accepted[member] != result):
            raise ValueError("invalid or conflicting member")
        accepted[member] = result
    if accepted.keys() != expected:
        raise ValueError("incomplete result set")
    return accepted

assert close_member_results({1, 2}, [(2, 9), (1, 7), (2, 9)]) == {1: 7, 2: 9}
for case in ([(1, 7)], [(1, 7), (2, 9), (2, 8)], [(1, 7), (2, 9), (3, 3)]):
    try:
        close_member_results({1, 2}, case)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid roster accepted")
print("synthetic result closure: three invalid cases rejected")
```

## Size worker pools by useful work

On a representative application, construct fixed-roster trials with increasing batch size and independent worker counts. Start at one thread per process; test combinations with actual solver threads only when necessary. Keep the same input, expected roster, random streams and acceptance policy. Establish whether worker memory duplicates a large coefficient matrix, compiled package state or reference dataset. Estimate simultaneous memory from measured worker and driver resident sets; avoid summing shared library pages without accounting for measurement semantics. Capture actual peak allocation memory as well as any cgroup limit.

Separate worker startup, environment and compilation cost from serialization, scheduling, solver execution and result aggregation. Include failed attempts and replay time in elapsed cost. A very large batch may reduce serialization requests but concentrate long-tail members and raise the amount of replay per failure. A smaller batch may distribute imbalanced work more smoothly, at the price of scheduler and message overhead. Compare accepted members per allocation-hour and whole-ensemble latency at fixed scientific accuracy, not raw invocations including duplicates.

Hold any profile that fails the roster, correctness, environment or memory tests. Revert to the accepted worker count and batch strategy, quarantine incomplete state, and replay only members whose accepted records are absent or invalid. The serial reference can be replaced only through a separately accepted scientific update. Cross-check with Wirewalk's [NumPy random-stream replay](/writing/numpy-seedsequence-hpc-ensemble-replay/) and [Dask task-granularity guide](/writing/dask-array-chunk-task-overhead-hpc/) for analogous but distinct execution models.
