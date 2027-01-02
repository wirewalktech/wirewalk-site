---
layout: resource
title: "HPC checkpoint capacity envelope and retention audit"
seo_title: "HPC Checkpoint Storage Capacity and Retention Calculator"
description: "Model overlapping checkpoint generations, failed writes and retained restart states across burst buffers and parallel storage with an offline Python calculator."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable capacity and recovery tool
permalink: /guides/checkpoint-capacity-envelope/
---

A checkpoint system that has enough space for one finished checkpoint may still exhaust storage during a write. The old restart state can coexist with a new state, temporary staging copies can occupy a separate resource, and a failed write can leave data behind. Buying sufficient nominal capacity for the final retained set is not the same as qualifying capacity during rotation and recovery.

Download the [offline Python audit](/assets/lab-tools/checkpoint-capacity-envelope.py), [known-answer JSON fixture](/assets/lab-tools/checkpoint-capacity-fixture.json) and [MIT license](/assets/lab-tools/LICENSE.txt). The tool uses Python 3 standard library only and performs no cluster, storage or network operations. It models an explicitly supplied ordered event sequence, not a filesystem implementation or a forecast of measured storage performance.

## When to use it

The [GROMACS 2025.4 restart documentation](https://manual.gromacs.org/documentation/2025.4/user-guide/managing-simulations.html) describes preserving the previous checkpoint under a separate name before generating its replacement. This illustrates why a healthy rotation can transiently require more than one generation. The [PyTorch distributed asynchronous checkpoint recipe](https://docs.pytorch.org/tutorials/recipes/distributed_async_checkpoint_recipe.html) discusses separate staging and write phases, additional memory pressure and limiting the number of asynchronous requests in flight. Their mechanisms are not identical. They motivate two explicit capacity reservations rather than assuming that a single value from a checkpoint directory is the whole footprint. References reviewed January 1, 2027; the GROMACS documentation is version pinned and the PyTorch tutorial is rolling.

Start from an approved test workload. Observe the maximum bytes occupied by one generation (not only its final logical file sizes), the number of simultaneous generations and allocation domains, how much remains after failure, and when retention proof and reclamation occur. If authorization does not permit a test, use conservative documented inputs and label the result a model. Keep a copy of the measurement provenance outside this JSON. Account for any physical redundancy, allocator rounding, snapshots, trash retention, metadata capacity, quota accounting and competing work at the appropriate storage boundary. Do not apply a redundancy factor twice to a pool already expressed in usable bytes.

## Define the model

| JSON field | Meaning |
|---|---|
| `pools.<id>.usable_bytes` | Approved byte ceiling for the modeled allocation domain, not raw manufacturer capacity |
| `pools.<id>.baseline_bytes` | Occupancy outside the explicitly modeled checkpoints |
| `workloads.<id>.minimum_committed` | Required count of independently validated, retained and restorable checkpoint generations |
| events[].time_s | Nonnegative integer relative time, nondecreasing; array order breaks ties |
| events[].op | reserve, commit, abort, delete |
| events[].workload / generation | Known workload and unique generation ID within it |
| reserve.bytes_by_pool | Positive, conservative per-pool capacity reservation for that generation |

The pools and workloads fields are JSON objects keyed by IDs. For the reserved footprint, count all concurrently held copies in each pool at the applicable accounting boundary. A reserve event immediately accounts the full upper-bound footprint instead of modeling individual write blocks. Commit certifies only an externally accepted restart state, not mere file creation or completion of an asynchronous staging operation. Abort never frees its space automatically. Delete explicitly releases the modeled generation footprint **only after externally confirmed reclamation**. A generation cannot be reused.

The four operations are intentionally coarse. All bytes for a generation stay reserved in their specified pools until its delete event. This can be conservative when staging copies disappear earlier; the tool cannot model partial release, different per-pool release times, or retrying the same generation in place. Do not model a partial release as deletion of a still-required restart state. Use a separate more granular model or conservative estimate when this limitation matters. The script does not check files, hashes, recovery viability or physical capacity. A generation is counted once, even when it includes multiple copies; two committed generations are not proof of independent failure domains.

## Interpret the local fixture

The bundled input is a deliberately small synthetic model with two shared pools and two workloads. It illustrates occupancy and a retention violation, not measured performance. Run:

```console
$ python3 checkpoint-capacity-envelope.py checkpoint-capacity-fixture.json
```

Actual output from the January 1, 2027 local execution (selected fields):

| Pool | Byte ceiling | Peak modeled bytes | Free bytes at peak occupancy | Final bytes |
|---|---:|---:|---:|---:|
| burst | 100 | 95 | 5 | 70 |
| parallel | 230 | 250 | -20 | 170 |

There are two findings: at event 5, the parallel pool would exceed the modeled byte ceiling by 20; at event 12, solver B deletes its last committed generation before its replacement is committed. Both workloads end with one committed generation, so checking the final state alone would miss both earlier failures. The tool returns exit status 1 for this fixture.

A failure reason does not authorize deleting data. Review actual placement, confirm available capacity, sequence rotation so the replacement is accepted first, and retain the old checkpoint until the new one is independently recoverable. Change the proposed event schedule or capacity envelope; rerun and compare both peak reservations and retention. When two events share a timestamp but ordering is not established, test both relevant orders: treating a deletion and write as atomic can hide either exhaustion or a momentary loss of every restore point.

## Validation and use in procurement

- Establish the actual usable ceiling under relevant quotas, operational reserve policy, failure-mode capacity, and growth outside this workload. Overlapping pools that share backing storage must not be modeled as independent physical capacity. Represent the ultimate shared bottleneck once, or separately check each applicable limit with explicit accounting.
- Record known existing checkpoint generations as reserve and commit events at the opening time. Starting from none permits initial creation; the retention requirement is checked on deletes of committed generations and at the model's end. A workload with insufficient initial protection but no early deletion is not flagged until the final check. Validate the initial state separately, and decide the latest acceptable age of recovery points outside the model.
- Keep failed reservations charged until confirmed deletion and reclamation. Inspect leftovers even when the model passes. A pass only means these supplied events did not cross modeled capacity/retention limits. It does not prove restart correctness, checkpoint age, capacity growth, quota enforcement or throughput.
- Validate one restoration from the modeled new generation on a separately authorized staging allocation. Capture restored progress, application-level numerical/semantic checks, filesystem resource usage, checkpoint and restart durations, and recovery behavior under the agreed failure boundary. See [scientific checkpoint recovery](/writing/distributed-ai-checkpoint-storage-restart-testing/) and [checkpoint tail qualification](/writing/hpc-block-queue-checkpoint-tail-qualification/).
- For a procurement gate use upper-bound generation footprints, synchronized worst-case rotations and cleanup lag across realistic job cohorts. Test uncertainty in unit order and resource pressure; require an agreed recovery objective and a witnessed restore as separate gates. See [cluster acceptance](/guides/cluster-acceptance/) and the [evidence integrity tool](/guides/benchmark-evidence-integrity/).

Exit status 0 means the supplied model passes, 1 means it contains at least one modeled capacity/retention violation, and 2 means invalid input or a read error. The local test suite independently checks interval ordering, failure retention, duplicate IDs, CLI error handling and 1,000 seeded synthetic sequences using a separate recomputed active-generation occupancy oracle. No physical benchmark, vendor capacity or client workload was measured.

Before reviewing retirement, use the [checkpoint retention dependency audit](/guides/checkpoint-retention-dependency-audit/) to trace shared objects across protected recovery points and avoid mistaking declared logical bytes for reclaimable physical storage.
