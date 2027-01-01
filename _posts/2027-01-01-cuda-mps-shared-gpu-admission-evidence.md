---
layout: post
title: "CUDA MPS v2 admission: qualify shared-GPU capacity with per-client evidence"
seo_title: "CUDA MPS v2 Shared GPU Admission and Validation"
description: "Qualify CUDA MPS sharing for trusted HPC tasks using GPU identity, client-visible limits, correctness, throughput and escalation gates."
summary: "A controlled MPS v2 qualification method that separates scheduler admission arithmetic, process identity, client-visible resource limits and genuinely measured performance."
date: "2027-01-01T16:39:08-05:00"
category: GPU Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cuda-mps-shared-gpu-admission-evidence/
tags: [HPC, CUDA, NVIDIA, MPS, GPU sharing, Scheduling, Benchmarking]
content_type: Technical guide
domain: HPC infrastructure
reference_topics: [accelerators, schedulers, benchmarking, parallel-programming]
---

For an ensemble of many short CUDA kernels, sharing one GPU among cooperating processes may improve utilization. But a GPU advertised as a particular count of shares is not thereby offering that many predictable execution partitions. The admission contract must describe who shares which device, what resource limits actually apply and whether each client's workload remains correct.

## Set the scope and version boundary

This guide covers legacy CUDA Multi-Process Service (MPS v2) on Volta and later GPUs in a controlled workload under one trusted user identity. It is not a configuration for MPS3, a MIG partitioning guide, support for arbitrary multi-tenant workloads, or a claim of security isolation. NVIDIA's [MPS environment reference for release 620](https://docs.nvidia.com/deploy/mps/620/appendix-environment-variables.html) distinguishes legacy and newer implementations. The [r590 MPS documentation](https://docs.nvidia.com/deploy/pdf/CUDA_Multi_Process_Service_Overview.pdf#page=36) documents the legacy control commands used below; confirm the actual installed release before use. Identify GPU UUID/model, installed driver and CUDA software release, MPS generation, kernel and scheduler integration, and match the deployed versions' documentation. Confirm supported control commands before running them.

MPS can limit client execution resources by active-thread percentage on supported GPUs. The percentage is not a hard reservation of a physical SM region, guaranteed throughput fraction, or a complete isolation contract. Other constraints can include memory bandwidth, persistent kernels, library behavior and device memory. MPS-specific device memory limiting is separate from execution resource limiting; record the configured values and observed workload demand separately.

## Assign identity before capacity

On a lab node allocated to the test, record the intended scheduler allocation and the physical GPU UUID. Within each client process, capture the CUDA-visible device UUID and reported available device memory from the application or a site-approved CUDA identity probe. Compare to the intended UUID rather than comparing ordinal zero from two different environments.

```bash
nvidia-smi --query-gpu=uuid,name,driver_version,memory.total --format=csv
printf 'CUDA_VISIBLE_DEVICES=%s\n' "${CUDA_VISIBLE_DEVICES-}"
printf 'CUDA_MPS_PIPE_DIRECTORY=%s\n' "${CUDA_MPS_PIPE_DIRECTORY-}"
```

Treat these as node/allocation discovery, not proof of per-client allocation. The process's own CUDA device identity is needed. On sites that use a daemon per allocation or a managed per-node daemon, confirm the exact owner, lifecycle and pipe directory with the administrator. Do not inspect an unrelated user's daemon or change a shared daemon.

For an already configured, approved isolated MPS v2 daemon, the control interface can expose server and client process IDs:

```bash
printf 'get_server_list\n' | nvidia-cuda-mps-control
# Set SERVER_PID to the confirmed server from this allocation.
printf 'get_client_list %s\n' "$SERVER_PID" | nvidia-cuda-mps-control
printf 'get_active_thread_percentage %s\n' "$SERVER_PID" |
  nvidia-cuda-mps-control
```

Run only when the installed legacy MPS control help confirms the commands and the operator has confirmed the intended pipe directory. Resolve actual device identity and correlate client PID plus job identity without exposing private production PIDs. Server-level reporting is not proof of every client setting. Consult the documented per-client environment, including `CUDA_MPS_ACTIVE_THREAD_PERCENTAGE` and `CUDA_MPS_PINNED_DEVICE_MEM_LIMIT`, and record settings from the actual process launch. NVIDIA documents that some default-setting changes apply to subsequent server/client creation; do not infer that changes retrofit existing CUDA contexts. Device ordinal remapping and memory limit syntax must be determined for the installed version.

## Design the qualification matrix

Use exactly one GPU with no unrelated allocations, a deterministic test workload per process, identical input and output lengths and the same driver/toolchain across cases. Do not use an arbitrary convenience microbenchmark as an application acceptance result. Select one relevant ensemble workload (for example, a set of independent short CUDA kernels with verified outputs), record data sizes, kernel sequence, warm-up and synchronization, and measure client completion end to end independently of aggregate GPU monitoring.

| Case | Active workload | Required observation |
|---|---|---|
| A | One client, no MPS | Correct baseline and repeated elapsed times |
| B | Two ordinary co-resident clients, no MPS, if policy permits | Per-client latency and combined correct work |
| C | One client under managed MPS v2 | Correctness and overhead relative to A |
| D | Two clients under the exact MPS share contract | Per-client latency distribution, completions, errors and aggregate correct work |
| E | Repeat D with the approved tighter client limit, in fresh processes | Whether configured policy remains compatible with workload correctness and latency |

Use a common launch barrier and predeclare trial count and warm-up exclusion; record host clocks and workload timestamps. Compare fixed useful work, not launched kernels. Verify a reference numerical tolerance, integrity of result count and all client exit statuses first. Include failures and timeouts explicitly. A single throughput gain does not compensate for an unacceptable slow client. For memory, capture each representative client's peak demand through approved instrumentation and test overlapping high-water-mark phases. Do not deliberately exhaust a shared GPU; if the workload exceeds the planned cap, stop the controlled test.

A GPU telemetry view can attribute utilization to the MPS server rather than individual clients. Use per-client application timings and identity evidence, and report aggregate telemetry separately. Never interpret utilization percentages as per-client completion or measured share guarantees.

## Check a normalized admission contract

The following executable fixture validates an illustrative *admission screen*, using synthetic values with no hardware claim. Require exactly the two intended clients, the same expected GPU UUID, a configured budget per client, a declared device memory budget after reserve, correct completions, confirmed coverage of overlapping peak phases and a latency threshold. This intentionally rejects a model whose planned sum exceeds budget even if the actual peaks might not coincide; relax that conservative policy only with separately reviewed workload evidence.

```python
def admit(clients, uuid, budget, max_ms, min_rate):
    if sorted(c[0] for c in clients) != ["A", "B"]:
        return "FAIL client coverage"
    if any(c[1] != uuid for c in clients):
        return "FAIL device identity"
    if sum(c[2] for c in clients) > budget:
        return "FAIL planned memory"
    if any(c[3] > c[2] or c[4] != 100 or not c[5]
           or c[6] > max_ms or c[7] <= 0 for c in clients):
        return "FAIL client evidence"
    if sum(c[7] for c in clients) < min_rate:
        return "FAIL useful-work rate"
    return "PASS modeled admission screen only"

# client, UUID, planned GiB, measured-input GiB, correct count,
# peak-phase coverage, p95 ms, correct tasks per common-window second
baseline = [("A", "gpu-lab", 12, 11, 100, True, 24, 4),
            ("B", "gpu-lab", 12, 10, 100, True, 25, 4)]
variants = {
    "complete": baseline,
    "wrong UUID": [baseline[0], ("B", "other", 12, 10, 100, True, 25, 4)],
    "slow client": [baseline[0], ("B", "gpu-lab", 12, 10, 100, True, 81, 4)],
    "overbook": [baseline[0], ("B", "gpu-lab", 24, 10, 100, True, 25, 4)],
    "missing overlap": [baseline[0], ("B", "gpu-lab", 12, 10, 100, False, 25, 4)],
}
for name, rows in variants.items():
    print(name + ":", admit(rows, "gpu-lab", 30, 50, 7))
```

Local execution of the modeled client records (no CUDA or GPU was used):

```console
complete: PASS modeled admission screen only
wrong UUID: FAIL device identity
slow client: FAIL client evidence
overbook: FAIL planned memory
missing overlap: FAIL client evidence
```

Production-grade evidence must additionally validate actual client context configuration, result integrity, repeated timings, reserve policy and client process coverage. This arithmetic cannot enforce GPU limits or establish fault isolation.

## Accept, scale or roll back

Agree beforehand on minimum aggregate correct work per unit time, maximum per-client latency relative to the baseline, required success count, memory budget and evidence coverage. Set those values from application objectives, not the illustrative fixture. If D passes the application's thresholds, qualify only the observed GPU/model, client mix, CUDA release, scheduler policy and workload size. If a tighter limit fails, do not advertise that share as available capacity.

For restoration, stop lab submissions, close only their client contexts normally and verify their exit. Have the authorized allocation owner restore or tear down the isolated managed MPS environment by the local procedure. Do not stop or restart a shared MPS daemon to change one test. Restore the scheduler resource contract and verify a new exclusive-GPU baseline before releasing the lab node. Use dedicated GPUs or a separately validated partitioning mechanism when the workload requires stronger predictability or isolation.

### Primary references

- [NVIDIA MPS: when to use MPS](https://docs.nvidia.com/deploy/mps/latest/when-to-use-mps.html).
- [NVIDIA MPS: tools and interface reference](https://docs.nvidia.com/deploy/mps/latest/appendix-tools-and-interface-reference.html).
- [NVIDIA MPS environment variables (release 620 documentation, including legacy MPS v2)](https://docs.nvidia.com/deploy/mps/620/appendix-environment-variables.html).

### Related Wirewalk references

- [NVIDIA MIG profile admission in Slurm](/writing/nvidia-mig-slurm-profile-admission/).
- [Kubernetes GPU sharing capacity contract](/writing/kubernetes-gpu-sharing-capacity-contract/).
- [Slurm cgroup v2 GPU isolation validation](/writing/slurm-cgroup-v2-gpu-isolation-validation/).
- [Wirewalk Reference Library](/library/).
