---
layout: post
title: Qualify GPU placement with Kubernetes local persistent volumes
seo_title: 'Kubernetes 1.36 Local PVs: Delayed Binding and GPU Node Affinity'
description: Validate static local storage and GPU co-location, distinguish binding from placement, and test unavailable-node recovery before trusting persistent scientific scratch.
summary: A small policy intersection model and versioned target plan distinguish delayed local-PV binding from premature binding, scheduler bypass and inaccessible data after node failure.
date: "2027-01-02T05:38:44-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/kubernetes-local-pv-delayed-binding-gpu-admission/
tags: [HPC, Kubernetes, GPUs, Local Storage, Persistent Volumes, Scheduling]
content_type: Technical guide
domain: HPC and AI local-storage scheduling and recovery
reference_topics: [schedulers, storage, accelerators, reliability, architecture-procurement]
---

A workflow that prepares a large molecular structure database or reads training shards repeatedly may benefit from node-local persistent storage. The most appropriate node for its storage claim is not necessarily the first node that has a suitable disk. The job may also need an available GPU, enough CPU memory, specific driver compatibility and a scientific data generation. If the storage object binds before those workload requirements are visible, it can become impossible to find an eligible node even though the cluster reports many free accelerator hours. A different failure occurs after a successful binding: when the node dies, the storage object cannot magically transfer its local files to another machine.

This article is scoped to the Kubernetes v1.36 API and statically provisioned local PersistentVolumes (PVs), not a distributed filesystem or a CSI driver that replicates data. The versioned [local volume documentation](https://v1-36.docs.kubernetes.io/docs/concepts/storage/volumes/#local) specifies that a local volume represents a disk, partition or directory on a node and is supplied through a static PV; dynamic provisioning is not supported by the built-in local volume type. The PV must specify its node affinity. Kubernetes uses that constraint to place a consuming Pod appropriately. The same documentation notes that a failed node can make its data inaccessible and that workloads need to tolerate that availability limitation or data loss, depending on the underlying storage. Review the exact local-volume mechanism in use: a vendor CSI storage class advertised as local storage can have a different provisioning and lifecycle contract.

The Kubernetes v1.36 [StorageClass documentation](https://v1-36.docs.kubernetes.io/docs/concepts/storage/storage-classes/#volume-binding-mode) distinguishes Immediate binding from WaitForFirstConsumer. Delayed binding allows a suitable volume to be selected or provisioned while considering the consumer Pod's scheduling constraints. The built-in local volume case uses precreated PVs, so the interesting result is selection of a matching existing PV. The provider-specific node or volume availability rules still apply. Setting spec.nodeName on the Pod to force placement bypasses the scheduler and can leave a claim using delayed binding pending; use a legitimate node selector or affinity when that constraint belongs to the workload policy. Confirm actual scheduler configuration instead of assuming all custom schedulers behave as the default.

## Treat the desired placement as an intersection

A target design can describe the acceptable local disk/node pairs instead of enumerating all disks and all GPUs independently. For each candidate pair, validate the local device inventory, PV path, node affinity and volume availability; match the StorageClass, capacity, access mode, volume mode and claim selectors; and intersect the result with the consumer Pod's scheduler constraints. Include actual available accelerator resources, requested profile or device semantics, CPU and memory requirements, approved node labels, tolerations and any workload affinity and topology policies. A count of GPUs shown in node capacity is not the same as currently allocatable capacity or the ability of that tenant to use the advertised device.

| Gate | Evidence | Reject when |
| --- | --- | --- |
| Physical local path | Verified device or filesystem mounted on the intended node; known test marker | Path silently falls back to a root-filesystem directory |
| PV inventory | Correct class, capacity, access mode, node affinity, owner and data generation | Missing or inconsistent identity |
| PVC request | Exact storage requested, namespace and expected data role | Wrong class or accidental default |
| Workload constraints | Expected accelerator profile, memory and placement requirements | No eligible node/PV pair |
| Selected placement | Actual Pod node, PV/PVC bound identity | Different node, unexpected disk or stale claim |
| Input and output | Independent data generation and correctness checks | Valid mount but wrong, partial or missing dataset |

Storage object capacity and a requested value do not prove a real filesystem has matching free space or that its mount has the required performance. When staging scientific data to a local disk, verify the actual filesystem/device and create a separate data ledger for what was copied. A previously successful claim does not prove the dataset remains current, and reading data from the wrong generation can create a convincing but scientifically incorrect output.

ReadWriteOnce, for example, restricts a volume's read-write mounting model to a single node; it does not by itself prove only one worker process writes to that filesystem. The Kubernetes v1.36 [PersistentVolume concepts](https://v1-36.docs.kubernetes.io/docs/concepts/storage/persistent-volumes/#access-modes) explains the supported access-mode semantics and the role of the underlying drivers. Explicitly define which component owns mutation and which files are immutable inputs. If a multi-Pod workflow needs concurrent writers, evaluate the provider and application-level consistency and data-sharing contract instead of treating a local PV as a shared POSIX filesystem across hosts. For distributed jobs that need the same checkpoint everywhere, authoritative shared or replicated storage is often a different architectural requirement.

## Exercise a small policy intersection model

This local Python fixture models three candidate local disk/node pairs with synthetic capacities: a small GPU node, a larger GPU node and a CPU-only node that has substantial local disk space. Its simplified checks consider a capacity request, required available GPU count, a supplied ready-node set and an optional already selected disk. The direct nodeName case is a modeled bypass signal, not a scheduler implementation. Save as volume_policy.py. No Kubernetes API call, scheduler plugin, CSI action, storage allocation or native accelerator execution takes place. The expected outputs are simple set intersections.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Volume:
    name: str
    node: str
    gib: int

pvs = [Volume("disk-a", "gpu-a", 100),
       Volume("disk-b", "gpu-b", 300),
       Volume("disk-c", "cpu-c", 300)]
node_gpu = {"gpu-a": 1, "gpu-b": 2, "cpu-c": 0}

def candidates(request, gpu_count, ready, selected_disk=None, direct_node=None):
    if direct_node is not None and selected_disk is None:
        return "bypass", []
    return "eligible", [
        (p.name, p.node) for p in pvs
        if p.gib >= request and p.node in ready
        and node_gpu[p.node] >= gpu_count
        and (selected_disk is None or p.name == selected_disk)
    ]

all_nodes = set(node_gpu)
assert candidates(200, 1, all_nodes) == ("eligible", [("disk-b", "gpu-b")])
print("delayed binding: one suitable local PV/node pair")
assert candidates(200, 1, all_nodes, "disk-c") == ("eligible", [])
print("premature binding to CPU-only node: no eligible placement")
assert candidates(200, 1, {"gpu-a", "cpu-c"}, "disk-b") == ("eligible", [])
print("bound disk-b after node loss: cannot move local data to another node")
assert candidates(200, 1, all_nodes, direct_node="gpu-b") == ("bypass", [])
print("direct nodeName without binding: modeled scheduler bypass")
print("synthetic intersection controls: PASS")
```

```console
$ python --version
Python 3.12.16
$ python volume_policy.py
delayed binding: one suitable local PV/node pair
premature binding to CPU-only node: no eligible placement
bound disk-b after node loss: cannot move local data to another node
direct nodeName without binding: modeled scheduler bypass
synthetic intersection controls: PASS
```

The model demonstrates why sufficient storage and sufficient accelerator capacity reported separately do not guarantee feasible placement. A premature binding to the CPU-only disk leaves no eligible placement even though another PV would satisfy the combined constraints if still available. An already bound local disk remains associated with its original node in the model; removing that node from the ready set blocks the workload. The last condition flags a modeled direct nodeName assignment without waiting for the scheduler. The actual Kubernetes behavior must be confirmed in the target version and configured deployment. The model does not implement scoring, preemption, PV/PVC controllers, CSI, multi-Pod scheduling, concurrent claims, taints, reclaim behavior or scheduler cache races.

## Stage a version-specific target qualification

Use an isolated nonproduction Kubernetes v1.36 test environment with at least two eligible lab nodes and a separate CPU-only or otherwise accelerator-ineligible node. Use exclusively prepared small local test disks and fake scientific data containing a unique approved dataset marker. Do not expose a production hostPath directory, data device or tenant claim. Use an approved dedicated StorageClass name and small test PVCs in a dedicated namespace. Determine how the administrators will reserve the local paths and ensure they have not become ordinary directories on a misconfigured node. Verify mounting and permissions from the intended node context before creating PV objects. Use Retain reclaim policy for the synthetic PVs so test records are not assumed deleted merely because a claim is removed; decide the cleanup path ahead of time.

The proposed object pattern is:

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: qual-local-static
provisioner: kubernetes.io/no-provisioner
volumeBindingMode: WaitForFirstConsumer
```

This reference is not an applied manifest. Supply a distinct cluster-scoped StorageClass only in the approved staging environment. For each intentionally prepared node, define a static local PV with that StorageClass, the actual authorized path under spec.local.path, volumeMode Filesystem, a stated capacity and appropriate accessModes, a Retain reclaim policy and required PV nodeAffinity matching the approved node identity. Use distinct PV names and controlled test-only content. Do not copy a vendor example path literally; inspect the actual test path, mount and capacity first. Compare the device inventory to the PV description and publish neither host paths nor credentials from actual production systems.

Create a staging PVC referencing the class explicitly and requesting an amount that distinguishes the small and large PVs. Confirm that its access and volume modes are compatible with the PVs. The consuming Pod should reference that claim and request the intended available accelerator resource, plus normal CPU and memory requirements, through the approved installed device plugin and scheduler. The commonly used NVIDIA resource name is not a portable substitute for reading the device plugin and actual node resource names. Use the already approved image and exact software digest; no image or namespace creation is required for the local Python fixture.

The versioned storage API allows preparing an independent read-only observation before starting the workload. Proposed commands in the staging context:

```bash
kubectl version
kubectl get storageclass qual-local-static -o yaml
kubectl get pv
kubectl -n qual-local get pvc,pods -o wide
```

The commands are proposed, not executed against a cluster. In the dedicated environment check the generated PVC-to-PV binding, node labels and affinity, Pod status and scheduler events. Ensure the actual client is using the intended context and inspect the exact relevant named objects rather than collecting unrelated tenant events. A bound PVC means the binding process chose a storage object, not that the container can mount it and verify data.

Run the following separate target cases using fresh synthetic claims where needed:

1. Create a delayed-binding PVC without a scheduled consuming Pod; retain the observed binding state. Create the eligible Pod, confirm the selected pair satisfies both disk and GPU constraints and validate a positive known-answer operation on the mounted marker and intended allocated device. Observe actual placement and object identities.
2. Construct a separate prebound or Immediate-binding control only in staging that selects a local PV whose node cannot satisfy the Pod requirements. Verify the scheduler/claim evidence and no admitted scientific output. Avoid marking a general Kubernetes scheduling error as evidence of a disk-specific cause without actual events and requirements.
3. Create a dedicated delayed-binding control with a controlled spec.nodeName bypass and unbound claim; check the observed claim behavior against the documentation. Use a new distinct claim and dispose of the test Pod through its normal lifecycle. Test the corrected label/affinity path separately.
4. Rehearse node unavailability using an approved staging-only failure mechanism. Demonstrate both actual workload scheduling state and the existing volume binding, and verify that the authoritative checkpoint is available through the independently designed recovery path. A Pending Pod with an old bound local disk is not a reason to remove node-affinity enforcement. If a new node and new disk are selected as part of an explicit recovery design, require a new verified copy and generation admission before resuming. Retain actual unavailable/censored cases instead of counting them as fast failover.

Measure accepted scientific results, staging bytes and time, actual recovery elapsed time, rejected node/PV matches and resource occupancy in the target experiment. A local disk throughput benchmark alone does not establish admitted GPU capacity. Match datasets, workload revision, hardware, storage media, image and correctness requirements when comparing local storage with a shared-storage design. Include time to obtain and validate the first useful dataset and restore it after loss, not only a warm in-place read.

## Admission and rollback

Accept only if all expected claims, nodes, mounts and accelerator resources reconcile with the workload contract, and invalid combinations fail without output being accepted. The local-volume design can be excellent for replaceable caches, but permanent unique data needs an independent recovery plan. Do not propose deleting PVs or altering affinity to force a claim onto another node. If a control fails, stop its test workload, preserve PV/PVC and node evidence, remove only approved test namespaced objects under the agreed cleanup procedure, coordinate PV retention with the administrator and restore the prior approved scheduling/storage design. Never wipe a retained PV path based only on a deleted claim.

Cross-check the broader [GPU topology spread and domain-loss qualification](/writing/kubernetes-gpu-topology-spread-domain-loss-qualification/) with the local PV constraint: rack distribution cannot compensate for unavailable local storage. The [Slurm node-local scratch staging and result publication guide](/writing/slurm-node-local-scratch-staging-result-publication/) describes related data-generation and result-publication concerns under a different scheduler.
