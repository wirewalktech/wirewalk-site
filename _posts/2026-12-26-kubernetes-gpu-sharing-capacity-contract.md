---
layout: post
title: "Dedicated GPUs, MIG and time slicing: define a capacity contract"
seo_title: "Kubernetes GPU Sharing: Dedicated GPU vs MIG vs Time Slicing"
description: "Select GPU sharing modes using fault and memory boundaries, resource names, mixed-workload acceptance and measurable service-level commitments."
summary: "Advertised shared-GPU resources are admission slots, not necessarily independent devices or proportionate compute capacity."
date: "2026-12-26T12:04:00-05:00"
category: "AI Infrastructure"
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/kubernetes-gpu-sharing-capacity-contract/
tags: [GPU, Kubernetes, MIG, Scheduling, Multi-tenancy, Procurement]
content_type: Architecture decision guide
domain: GPU and accelerator systems
---

A cluster can advertise hundreds of GPU resources without containing hundreds of physical GPU devices. That can be a useful scheduling model for lightweight jobs. It is also a misleading basis for a procurement forecast if a replica, a GPU instance and a full GPU are counted as equivalent capacity.

The [NVIDIA GPU Operator 24.6.1 time-slicing documentation](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/24.6.0/gpu-sharing.html) describes the distinction precisely: time-sliced replicas share underlying GPU access rather than providing a reserved proportion of the processor, and there is no GPU-memory or fault separation between those replicas. Supported MIG hardware can expose predefined partitions with hardware-enforced memory and fault isolation between instances; sharing a MIG instance by time slicing introduces a shared boundary again. These are documented mechanisms for that operator version. Check the specific installed release, hardware profile and driver for your cluster before implementing them.

## 1. Define the tenant and workload before picking a mode

Classify the workload as interactive serving, independent batch, multi-GPU distributed training, or a short educational job. List its minimum device memory, concurrency requirement, sensitivity to latency spikes, and consequences if another resident process fails. Separately assess tenancy and host-level security. MIG isolation is not a complete independent security architecture; users may still share a host, driver lifecycle, power and cooling.

| Candidate allocation | Useful starting point | Acceptance boundary |
| --- | --- | --- |
| Dedicated physical GPU | Full-device training, substantial fixed-memory jobs, unpredictable neighbors | Full device belongs to one scheduled job; host and service fault domains may still be shared. |
| Dedicated MIG instance on supported hardware | Concurrent jobs fitting a documented instance profile | Prove profile resources, application fit, instance-level behavior and host-failure consequences. |
| Time-sliced GPU replica | Opportunistic dev or low-duty workloads with tolerant isolation/latency needs | Shared physical device and unreserved compute; evaluate concurrent memory demand and interference. |
| Time-sliced MIG instance | Small tolerant jobs inside an instance pool | MIG separates instances but jobs sharing one instance still share it. |

Admit a workload against the memory capacity of the thing it can actually use. A job that requires communication across multiple GPUs needs separate verification of topology and collective compatibility for that resource mode. A scheduler accepting the request does not prove the communication path exists.

## 2. Audit advertised versus requested resources

The [Kubernetes GPU scheduling guide](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/) describes device-plugin resource admission. The following read-only inspection assumes an approved Kubernetes context, an existing GPU Operator deployment, and credentials permitted to read node metadata. Limit the output to the node/resource keys of interest and preserve it in restricted evidence; a cluster's inventory should not be published.

```bash
kubectl config current-context
kubectl get nodes -o custom-columns='NAME:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'
kubectl describe node YOUR-APPROVED-NODE
```

The allocatable GPU count is the scheduling API's view. It is not a physical inventory. Examine the resource key, capacity and allocatable fields, operator labels including the GPU product/replica labels where configured, and deployment settings. Compare against the approved node's physical GPU and instance inventory collected separately. In the documented operator release, a shared resource can retain or change its resource name by configuration. Therefore do not interpret an ordinary-looking resource key as proof of dedicated placement.

Use explicit distinct resource pools and workload policy so a job requiring exclusive access cannot silently land in an oversubscribed pool. Require the approved exact profile in a request for a MIG instance. Keep node policy, labels and deployment configuration under change review.

## 3. Prove the admission unit under contention

Before a deployment change, reserve staging nodes with no important tenant work. Define two independent bounded jobs with measured standalone service demand, plus a representative aggregate request trace. Run each independently in every eligible resource pool, then together with fixed offered work and a common duration. Include memory demand changes within the declared application envelope. Do not deliberately exhaust or crash a shared production device.

Measure accepted results per second, per-job tail latency and failure/rejection counts, plus each job's allocated model footprint and physical resource identity. Collect per-pod application metrics, because the linked GPU Operator documentation notes a limitation associating DCGM exporter metrics with containers under time slicing. A GPU aggregate is not sufficient evidence of an individual pod's service.

If the design depends on a fault-isolation property, qualify it with a vendor-approved maintenance/lab procedure, not an accidental production fault. Separate GPU instance failure from host, driver and network failure. Include admission denial tests for incompatible workloads and an unchanged baseline exclusive GPU pool.

## 4. Commit to service, not advertised replicas

A sizing worksheet should have separate columns for physical devices, instances per device/profile, replica admission slots per instance, maximum tested concurrent jobs and verified results per second by service class. Do not multiply physical throughput by scheduler replica count. For latency-critical services, qualify minimum accepted results under the worst allowed co-residency mix, not the peak isolated number.

If the new pool misses the service contract, stop admitting its workload class and return it to the previously qualified pool. Drain the staged nodes before reclaiming their previous GPU mode/configuration; use the exact installed operator's documented lifecycle and verify resource availability and admission afterward. Avoid toggling device modes on live tenant workloads.

This is a decision and acceptance procedure rather than a measured comparison of GPU modes. Keep [GPU isolation enforcement](/writing/slurm-cgroup-v2-gpu-isolation-validation/) and [service-class goodput](/writing/audit-inference-goodput-by-service-class/) as separate acceptance topics. The right sharing mode is the one whose measured capacity and failure consequences match the actual workload.

[More in the HPC engineering field library](/guides/engineering-field-library/#gpu-accelerators).
