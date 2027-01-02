---
layout: post
title: "Verify Kubernetes CPU and GPU NUMA placement before admitting latency-sensitive AI pods"
seo_title: "Kubernetes GPU NUMA Alignment: CPU Manager and Topology Manager"
description: "Validate kubelet topology admission with Guaranteed pods, dedicated CPU allocations and device-plugin hints, including a negative placement control."
summary: "Check actual placement and rejection behavior before promoting a topology-aware GPU node pool."
date: "2027-01-01T07:57:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/kubernetes-gpu-numa-admission-contract/
tags: [Kubernetes, NUMA, GPU, CPU Manager, Topology Manager, Scheduling]
content_type: Technical guide
domain: Workload orchestration
---

Kubernetes might place a GPU inference pod on a node with ample CPUs and a free accelerator, yet allocate the host-side workers far from that accelerator. This can matter when input preprocessing, DMA and network I/O interact with different NUMA domains. An admission test must demonstrate that the resources granted to a container are compatible with the desired topology, not merely show that the node has enough aggregate inventory.

This is a staging design for Linux Kubernetes v1.35. The [Topology Manager policy](https://v1-35.docs.kubernetes.io/docs/tasks/administer-cluster/topology-manager/) and [CPU Manager policy](https://v1-35.docs.kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/) are node-local kubelet features, not replacements for workload-level GPU allocation or global scheduler constraints. Nothing was executed against a Kubernetes cluster for this article.

## 1. Inventory the actual node boundary

Use a dedicated disposable node pool with a deployment record for kubelet and runtime versions, GPU driver and device-plugin versions, SMT topology, kernel and scheduler settings. The node administrator should capture:

```bash
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
nvidia-smi topo -m
nvidia-smi --query-gpu=uuid,pci.bus_id,name --format=csv
```

Capture CPU availability and topology of exposed device resources. The [device plugin integration documentation](https://v1-35.docs.kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/) describes NUMA hints via the plugin's `TopologyInfo`. A device with no reported preference is not evidence that it sits near all CPUs. Verify the actual plugin's version and topology reporting, including whether an RDMA NIC is exposed as a separate aligned device. Network interface locality and physical memory placement do not automatically follow from CPU allocation alone.

## 2. Configure a staged policy, not a live shortcut

The v1.35 documentation allows a static CPU manager and a pod-scoped, single-NUMA-node topology policy. Here's the relevant fragment of the approved kubelet configuration; merge it into the existing configuration instead of replacing that file.

```yaml
cpuManagerPolicy: static
topologyManagerPolicy: single-numa-node
topologyManagerScope: pod
```

The CPU Manager static policy requires a nonzero CPU reservation. Use the node image's reviewed reservation or explicit reserved CPUs and account for system daemons and sibling threads. Guaranteed pods with whole-number CPU requests can receive exclusive CPUs; a millicore burstable allocation is not equivalent. A static CPU policy alone does not enforce single-NUMA admission. Neither policy proves that every worker thread actually ran efficiently.

Changing CPU Manager policy on an existing node requires the documented drain, kubelet stop, checkpoint clearing, configuration change and restart sequence. Do this via the node image lifecycle, respecting disruption budgets and protecting workloads. Do not edit CPU manager state on a functioning multi-tenant node. A clean disposable node built with the candidate policy avoids risking existing state.

## 3. Run positive and negative staging cases

Create a dedicated namespace and use an approved digest-pinned image that includes `nvidia-smi`, `lscpu` and a shell. The following container fragment requires the actual plugin to expose `nvidia.com/gpu`; replace the image placeholder in a complete pod manifest and enforce node selection to the staged pool. Requests and limits for CPU and memory must be equal for all containers in the pod, including any sidecars, for Guaranteed QoS.

```yaml
resources:
  requests:
    cpu: "4"
    memory: "4Gi"
    nvidia.com/gpu: "1"
  limits:
    cpu: "4"
    memory: "4Gi"
    nvidia.com/gpu: "1"
```

Use a CPU count that fits a single NUMA node given reserved and already allocated CPU resources. For a negative control, request more exclusive CPUs than any individual NUMA node can provide while leaving enough total allocatable resources for the scheduler to bind the pod. Select a GPU/CPU combination incompatible on a single node according to the actual topology and hints. A scheduler refusal due to total insufficient resources is not a test of kubelet admission.

For a successfully bound running pod, collect placement from inside the container:

```bash
kubectl -n staging get pod placement-probe -o wide
kubectl -n staging get pod placement-probe -o jsonpath='{.status.qosClass}'
kubectl -n staging exec placement-probe -- sh -c \
  'grep -E "^(Cpus_allowed_list|Mems_allowed_list):" /proc/self/status; nvidia-smi -L'
kubectl -n staging describe pod placement-probe
```

The CPU list is the allowed mask for the queried process, not proof of actual scheduling history. Cross-reference it against host topology and the explicit allocated GPU UUID; the memory mask constrains placement, not the NUMA location of resident pages. The negative control should reach node-local admission and be rejected because no acceptable topology exists, visible through Pod state and events. Node capacity shortage, plugin failure and wrong QoS are separate failures. Do not interpret an admitted negative control as success; inspect hint providers and actual placement.

## 4. Promote a node class, not a universal constraint

Retain the accepted positive and rejected negative records, plus relevant end-to-end throughput and latency comparisons on matched workloads. A single-NUMA constraint can reduce feasible placements and fragment capacity; multi-device training profiles may legitimately span domains. Keep distinct node pools and workload classes when their topology requirements differ. If the policy fails, remove the staged workload objects and return the staged pool to its prior approved image and policy using the same drain and checkpoint process. Preserve the distinction between placement admission and runtime workload correctness.

See also [GPU sharing capacity contracts](/writing/kubernetes-gpu-sharing-capacity-contract/) and [multi-rail Kubernetes RDMA](/writing/kubernetes-multi-rail-rdma-gpu-setup-troubleshooting/).

Related engineering method: [Qualify GPU replica topology spread when a rack disappears](/writing/kubernetes-gpu-topology-spread-domain-loss-qualification/).
