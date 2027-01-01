---
layout: post
title: "Audit Kubernetes GPU assignments with the kubelet PodResources API"
seo_title: "Kubernetes GPU Assignment Audit: PodResources and Device Plugin IDs"
description: "Reconcile GPU scheduling intent with actual node-local allocation using Kubernetes v1.34 PodResources, while handling MIG and opaque IDs correctly."
summary: "A read-only reconciliation workflow for GPU requests, node allocatable resources and device-plugin assignments without treating resource counts as physical GPU inventory."
date: "2027-01-01T09:23:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/kubernetes-podresources-gpu-assignment-audit/
tags: [HPC, AI Infrastructure, Kubernetes, GPU, Device plugins, Observability]
content_type: Technical guide
domain: Scheduling and orchestration
---

A Kubernetes node can advertise accelerator capacity, and a Pod can request it, but neither fact tells an operator exactly which device the kubelet assigned to a particular container. This matters when debugging an inference worker that unexpectedly reports the wrong GPU type, comparing exclusive accelerator allocations to partitioned resources, or correlating device-level telemetry with a scientific workload.

**Evidence:** documentation-based procedure for Kubernetes v1.34 device plugins. The node API queries and accelerator checks have not been executed against a cluster.

## Three different inventories

| View | What it proves | What it does not prove |
| --- | --- | --- |
| Node object capacity/allocatable | Resource counts reported to scheduling | The identity of a container's GPU |
| Pod resource limits and placement | Requested contract and assigned node | Actual assigned device-plugin identifier |
| Kubelet PodResources API | Node-local container assignment identifiers | Physical device equivalence across plugins or sharing modes |

The v1.34 device plugin documentation describes the node-local gRPC service `PodResourcesLister`. Its `List` endpoint reports Pods and containers, their allocated device resources, device IDs and topology information when available. CPU IDs in that service relate to exclusive allocations, not every CPU a container can execute on. The `GetAllocatableResources` response can provide device inventory context and is stable since v1.28. Health changes are not necessarily reflected in that inventory; avoid treating it by itself as the current set of free healthy GPUs.

## Collect the Kubernetes view first

On a disposable GPU qualification node or with explicitly authorized operations credentials, record the server and kubelet versions, device-plugin image or package version, resource names, sharing policy and node conditions. Keep Pod names and device identifiers in authorized private storage. Read-only queries:

```bash
kubectl version
kubectl get node "$NODE" -o json
kubectl get pods -A --field-selector "spec.nodeName=$NODE" -o json
```

Scope the node variable to one specifically selected hostname. Comparing these objects from different moments can introduce races if a workload is being created or deleted. Prefer a stable controlled workload for the first capture.

## Inspect the existing node-local collector

Have an authorized administrator query `List` and `GetAllocatableResources` through an existing approved gRPC client that uses the matching v1 PodResources API definition. The published kubelet endpoint is `/var/lib/kubelet/pod-resources/kubelet.sock`. Do not give ordinary workload containers access to that socket: it can reveal other workloads' resource assignments. Do not create a privileged DaemonSet simply to perform ad hoc troubleshooting. For already-approved monitoring agents, the v1.34 docs recommend mounting the parent directory rather than the socket inode so a kubelet restart does not leave the agent pinned to an obsolete socket. That deployment change should be reviewed separately.

Produce a reconciliation row containing timestamp, node, namespace, Pod, container, extended resource name, device ID, reported NUMA topology if supplied, and corresponding expected resource class. Preserve opaque device IDs verbatim within the private record. A resource such as a MIG profile or an advertised shared-GPU unit is not automatically equivalent to one exclusive physical GPU. Only map plugin IDs to vendor identities using a verified plugin-specific method, accounting for aliases and partitioning.

## Exercise the assignment lifecycle

Start a single approved diagnostic container on the qualified node with a supported extended-resource request and known workload image. Capture the three views after allocation settles. Inside that container, use the installed vendor's documented read-only device enumeration tool; for NVIDIA, an approved image with NVML support can use `nvidia-smi -L`. Match the result to the declared allocation semantics rather than expecting the same string from every plugin.

Stop the diagnostic workload using its approved controller and wait for normal teardown. Verify the old assignment disappears from the node-local API, then admit another controlled job. A repeated ID within a sharing configuration can be expected, while a repeated exclusive physical device in simultaneously running containers needs investigation. A disappeared ID could be device health, plugin restart or sampling-time churn, not automatically corruption. Recheck both APIs and plugin health in the same window.

## Release gates

Reject the exclusive-GPU configuration if the container sees an unintended accelerator class, if declared exclusive assignments conflict after identity mapping, or if the runtime's visible device set violates the approved plugin contract. Mark ambiguous or incomplete topology records unknown rather than inventing NUMA locality. For shared accelerators, check the documented sharing contract and separately test memory, latency and throughput isolation; assignment identity alone does not establish isolation or performance.

After the test, verify the node and plugin health, remove the uniquely named diagnostic workload and keep only the authorized inventory record. If an existing collector cannot recover after kubelet restart, report that monitoring gap rather than expanding privileges without approval.

## Primary reference and related engineering

- [Kubernetes v1.34: Device Plugins, monitoring device plugin resources](https://v1-34.docs.kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/).
- [NVIDIA System Management Interface documentation](https://docs.nvidia.com/deploy/nvidia-smi/index.html).
- Related: [GPU NUMA admission contract](/writing/kubernetes-gpu-numa-admission-contract/), [GPU sharing capacity contract](/writing/kubernetes-gpu-sharing-capacity-contract/), and [DCGM telemetry attribution](/writing/dcgm-gpu-telemetry-job-attribution/).
