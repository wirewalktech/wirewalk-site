---
layout: post
title: "Qualify heterogeneous Slurm jobs before coupling CPU and GPU stages"
seo_title: "Slurm Heterogeneous Jobs: CPU and GPU Component Placement"
description: "Validate Slurm heterogeneous allocations and component-specific job steps for scientific workflows with different CPU, memory and accelerator requirements."
summary: "Verify concurrent resource admission, explicit component selection and failure behavior before putting coupled CPU/GPU scientific applications into one Slurm allocation."
date: "2026-12-26T12:03:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/slurm-heterogeneous-job-component-placement/
tags: [Slurm, HPC, GPU, MPI, Scheduling]
content_type: Technical guide
domain: Workload orchestration
---

A streaming scientific workflow may combine a high-memory CPU process with GPU inference workers that must start together. Giving every rank the same accelerator request wastes accelerators on the CPU stage; independent jobs can instead leave one stage waiting for the other while holding resources. Slurm heterogeneous jobs express resource requirements for the components of a single coordinated allocation. They solve an admission problem, not the application's readiness, discovery or recovery protocols.

This runbook is for administrators and application teams validating a small, authorized staging partition. Heterogeneous jobs appeared in Slurm 17.11; the [current SchedMD heterogeneous-job guide](https://slurm.schedmd.com/heterogeneous_jobs.html), reviewed December 26, 2026, documents component options, launch semantics and limitations. Confirm your installed release with `srun --version` and consult its matching help. The commands below are a proposed staging procedure, not a recorded cluster session.

## 1. Record resources required at the same time

Use the application graph to identify the coupled phase. A CPU preprocessing operation that can finish before GPU work starts usually belongs in a separate dependency job. A live producer and consumer that exchange bounded in-flight data may justify a heterogeneous allocation.

For each component record:

- CPU cores, memory and accelerator count/type per node, plus wall time.
- Required process topology, communication endpoint and compatible network.
- Account, partition, QOS, site constraints and shared filesystem visibility.
- Time between resource acquisition and readiness, plus behavior when one process fails.

The scheduler needs all components concurrently available. Where partitions overlap, the resource choice for one component can impede the other. A GPU pool marketed as containing CPU capacity is not necessarily disjoint from a CPU partition's node set. Inspect the available node and partition membership first:

```bash
sinfo -N -o '%N %P %t %c %m %G'
scontrol show config | grep -E 'SchedulerType|SelectType|TaskPlugin'
srun --version
```

Heterogeneous job admission uses the backfill scheduler. SchedMD's guide lists limits, including no heterogeneous job arrays, and license requests on the first component only. Do not assume a mixed allocation can migrate between federated clusters.

## 2. Probe allocation and step selection independently

Create a minimal batch script on the shared filesystem. Confirm the site's actual partition and GPU GRES names before submitting. This deliberately does not start an application, and requests only two small staging components for five minutes. The allocation may remain pending on a busy staging system; follow site policy.

```bash
#!/bin/bash
set -euo pipefail

printf 'leader=%s components=%s\n' \
  "${SLURM_JOB_ID:?}" "${SLURM_HET_SIZE:?}"
printf 'CPU nodes=%s GPU nodes=%s\n' \
  "${SLURM_JOB_NODELIST_HET_GROUP_0:?}" \
  "${SLURM_JOB_NODELIST_HET_GROUP_1:?}"

srun --het-group=0 --ntasks=1 bash -c '
  hostname
  grep Cpus_allowed_list /proc/self/status
'
srun --het-group=1 --ntasks=1 bash -c '
  hostname
  grep Cpus_allowed_list /proc/self/status
  printf "CUDA_VISIBLE_DEVICES=%s\n" "${CUDA_VISIBLE_DEVICES:-unset}"
'
```

With that script saved as `placement.sh`, use the site's equivalent of this request:

```bash
sbatch --parsable --time=00:05:00 \
  --partition=cpu-stage --nodes=1 --ntasks=1 \
  --cpus-per-task=4 --mem=4G \
  : --partition=gpu-stage --nodes=1 --ntasks=1 \
  --cpus-per-task=2 --mem=4G --gres=gpu:1 placement.sh
```

Record the returned identifier. Do not infer the GPU's device ID from a node-local ordinal alone; check the visible device and allocated instance using the appropriate vendor utility in a job step. Cgroup and GRES behavior are site-dependent. See the [GPU isolation guide](/writing/slurm-cgroup-v2-gpu-isolation-validation/) for the independent device boundary check.

The batch script runs in the first component, and an unqualified `srun` normally addresses component zero. The explicit `--het-group` selection above is therefore load-bearing. These two sequential probes establish allocation and individual launch capabilities; they do not yet demonstrate simultaneous communication. Cross-component heterogeneous steps depend on the MPI implementation and Slurm's MPI plugin. Do not replace them with an unqualified `mpirun` and expect the right mapping.

## 3. Prove the application contract

Run a bounded CPU/GPU handshake using non-sensitive test data and a site-approved communication endpoint. Start the consumer and producer under separate selected steps; arrange a readiness timeout and graceful cleanup of both stages in the orchestrating script. A PID for the CPU stage is not proof that it can send data. Exchange a sequence-numbered payload, verify its checksum and require an acknowledgement. Then repeat with one component deliberately failing a benign test-port or readiness check; do not disrupt a network or shared service.

| Gate | Evidence |
| --- | --- |
| Placement | Node lists and step logs match the approved resource map; no rank silently lands on the other component. |
| Readiness | Both stages reach independently declared ready states and complete the handshake within a bounded interval. |
| Data correctness | The consumer sees the expected sequence and validates the payload; duplicate or missing messages are counted. |
| Failure | A missing consumer, failed producer or deadline expiry exits the workflow predictably and releases its own resources. |
| Economics | Time spent waiting for the other stage is visible; accepted output per allocated CPU/GPU-hour supports the mixed design. |

The fallback design is a validated staging pipeline using dependency jobs, separate resource pools and a durable intermediate result. Retain the previous batch scripts and compare the two designs using the same dataset, output criteria and end-to-end service definition. Use the heterogeneous design only if simultaneous operation is necessary and its admission and recovery costs are acceptable.

**Sources:** [SchedMD heterogeneous jobs](https://slurm.schedmd.com/heterogeneous_jobs.html), [srun manual](https://slurm.schedmd.com/srun.html), [Slurm GRES guide](https://slurm.schedmd.com/gres.html). Verified documentation only; no live Slurm, GPU or MPI execution is claimed here.

[More in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).

Related engineering method: [Validate Slurm job-step resource isolation before overlapping HPC phases](/writing/slurm-exact-overlap-job-step-admission/).
