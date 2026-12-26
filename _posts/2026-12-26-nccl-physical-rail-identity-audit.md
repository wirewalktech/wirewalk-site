---
layout: post
title: "Find a crossed NCCL rail before blaming collective algorithms"
seo_title: "NCCL Multi-Rail GPU Fabric: Physical NIC Identity and Cross-NIC Audit"
description: "Map NCCL rank and NIC selections to physical fabric rails and verify rail-specific paths before collective performance tuning."
summary: "An adapter named mlx5_0 is not necessarily rail zero on every host. Reconcile actual cable endpoints and isolated canary traffic."
date: "2026-12-26T12:00:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/nccl-physical-rail-identity-audit/
tags: [NCCL, GPU, RDMA, Multi-rail, InfiniBand, Ethernet]
content_type: Troubleshooting runbook
domain: High-speed networking
---

In a nominally symmetric GPU pod, every compute node may have the same NIC count and locally enumerated names, while a replacement board, changed enumeration or crossed cable maps one adapter to another rail. A full all-reduce benchmark then sees the resulting topology and scheduling behavior together; it cannot tell you whether the physical rail identity was correct. Establish the map before changing algorithms or deciding that a rail-optimized architecture cannot deliver.

This is a wiring and identity audit, not a generic guide to NCCL bandwidth. See [collective bandwidth tests](/writing/nccl-tests-collective-bandwidth/) for interpreting algorithm and bus bandwidth; [multi-rail MPI](/writing/mpi-multirail-multileg/) deals with how a different software stack uses additional rails.

## Build a cross-host, not local-name, inventory

Use the intended rail/plane labels from the fabric design, and map them to the live switch port and actual NIC hardware path. The source of truth for switch-facing identity is the authorized cabling/inventory and actual switch-port observation; a local counter only tells you traffic passed that local port.

On each reserved node, capture hardware and local maps with read-only queries. Record driver and firmware versions alongside the output. Do not reset counters or access NIC firmware modification tools for this check.

```bash
hostname
nvidia-smi topo -m
rdma link show
for d in /sys/class/infiniband/*; do
  [ -e "$d/device" ] || continue
  printf '%s %s\n' "${d##*/}" "$(readlink -f "$d/device")"
  for p in "$d"/ports/*; do
    [ -r "$p/state" ] || continue
    printf '%s %s\n' "$p" "$(cat "$p/state")"
  done
done
```

Maintain one row for every physical NIC port:

| Column | Required identity |
| --- | --- |
| Node/GPU locality | Node inventory ID, GPU UUID and PCI location; relevant NUMA distance |
| Adapter | HCA name, port, PCI address, hardware identity |
| Cable/route | Approved cable identifier, peer switch, physical port, actual rail and plane |
| Runtime selection | Job rank/communicator membership, HCA/port selected, transport type |
| Evidence | Synchronized endpoint and switch-port counter deltas |

If a host has two distinct hardware ports terminating in the wrong rail relation, treat it as a physical inventory mismatch even if aggregate bandwidth is acceptable on a short test.

## Test one rail at a time

Select a small, approved two-node test reservation with matching intended GPU subsets. Confirm pair connectivity using the installed vendor-supported test for the actual fabric and memory path. Then use a compatible NCCL build and matching NCCL test binary to run bounded short collective comparisons. Hold message sizes, ranks, algorithm defaults and duration constant. Preserve the original per-job environment and log it at both endpoints.

The archived [NCCL 2.27.5 environment-variable documentation](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2276/user-guide/docs/env.html#nccl-ib-hca) documents HCA and port filtering, including exact-name matching. If the installed version and network plugin respect that variable, use per-host bindings derived from the audited inventory, not a common HCA string inferred from the first node. For an authorized host where rail A really maps to `mlx5_0` port 1, the job-local settings could be:

```bash
export NCCL_IB_HCA='=mlx5_0:1'
export NCCL_DEBUG=INFO
```

These assign environment variables only; they do not prove the provider selected that interface. Use the documented launcher to propagate the appropriate per-host value; do not extend this override to unrelated users. Check the logs for transport selection and correlate actual physical port deltas during the bounded test. A socket fallback or network plugin with different filtering semantics invalidates the single-rail conclusion.

The [same NCCL reference for CROSS_NIC](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2276/user-guide/docs/env.html#nccl-cross-nic) explains why policy depends on topology. For a rail-optimized design with slower inter-rail links, testing same-NIC preference can be valuable. On a shared switch fabric, strict matching may be counterproductive. Even a nominal same-NIC policy is not an unconditional guarantee of no cross-rail traffic when communicator members differ between nodes.

## Localize the mismatch, then restore normal policy

Repeat for each rail pair, then swap to a second node pair from a different leaf/rack. If the selected local HCA reports bytes but the expected peer switch port does not, check switch inventory and cabling. If expected physical ports are active and throughput is still uneven, inspect GPU affinity, communicator geometry, active networking plugin and contention before assuming a crossed cable.

A cross-rail result can also be correct when traffic is intentionally forwarded through an inter-rail path. Classify that against the approved design and runtime evidence, not against the HCA suffix. If cabling correction is required, perform it only during an authorized maintenance interval with both ends identified, and document the previous and corrected maps. Restore the supported baseline configuration if the change does not reproduce the intended identity and performance.

Clear the job-scoped diagnostic overrides after the run (or restore the recorded prior values), then rerun the ordinary multi-rail workload. Acceptance requires both a reconciled rail map and repeatable application results: successful data checks, stable completion, expected traffic placement and performance relative to the agreed baseline. This is a documented diagnostic method, not measured NCCL performance or a claim about a particular deployed cluster.

[More in the HPC engineering field library](/guides/engineering-field-library/#fabric-storage).
