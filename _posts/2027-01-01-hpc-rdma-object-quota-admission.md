---
layout: post
title: "Qualify RDMA object headroom for repeated HPC job launches"
seo_title: "Linux RDMA cgroup HCA Object Quotas and HPC Job Admission"
description: "Check HCA handle and object headroom, resource-tracker evidence and teardown across repeated MPI or distributed training allocations."
summary: "Separate an RDMA object-quota failure from link health, memory-registration limits and the application's communication protocol."
date: "2027-01-01T11:27:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/hpc-rdma-object-quota-admission/
tags: [HPC, RDMA, InfiniBand, RoCE, cgroup v2, MPI, Operations]
content_type: Technical guide
domain: High-speed networking
---

An HPC node can pass a link test and a small two-rank transfer yet fail to establish communication on a larger launch. More processes and connections can consume more RDMA device resources, independently of link speed and the memory registration byte limit. A second launch on the same node may be revealing if objects from a previous allocation are still present or if the surrounding cgroup is already consuming its quota.

The [Linux 6.12 cgroup v2 RDMA controller reference](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html#rdma) documents limits and current usage for HCA handles and objects on a per-device basis. The [upstream iproute2 rdma-resource manual](https://github.com/iproute2/iproute2/blob/main/man/man8/rdma-resource.8) documents read-only resource query forms; confirm their availability using the installed iproute2 version. Both were checked January 1, 2027. This is a documentation-based qualification plan for an authorized staging allocation, with a separately executed modeled arithmetic fixture; no HCA or MPI system was tested here.

## Establish identity and the accounting scope

Start at the same process that owns the communication context. Record the job identifier, process cgroup and network namespace, selected interface, PCI identity, provider version and RDMA device name. A netdevice, RDMA link and device are distinct naming layers; distinguish the chosen physical rails rather than relying on a prefix such as mlx5.

Read-only inspection on a staging test node:

```bash
uname -r
rdma -V
rdma dev show
rdma link show
cat "/proc/$PID/cgroup"
findmnt -t cgroup2
cat "/proc/$PID/limits"
```

Resolve CG to the host-approved directory matching the owning process's cgroup namespace and mount root. Check the selected cgroup and its relevant enclosing groups. These are observations, not writes:

```bash
cat "$CG/rdma.max"
cat "$CG/rdma.current"
```

The Linux reference defines the keys hca_handle and hca_object. They are count limits, not bandwidth, pinned bytes or number of GPUs. Compare the same key for the same RDMA device at each relevant scope, using the actual recorded limit. Do not assume an absent row or unavailable controller is zero usage or unlimited capacity: establish whether the installed kernel exposes it and whether accounting is enabled for the job. A row set to max has no finite configured cap for that key in that row; the whole allocation can still be constrained by another scope, provider or hardware.

The number of tracked resources varies with runtime, network provider, rank and communication strategy. Do not infer a fixed QP count per MPI rank from these interfaces; measure the intended communication pattern.

## Reconcile aggregate usage with resource tracking

On an operator-approved and otherwise idle staging node, use the installed iproute2 tool to inspect the chosen device. These forms are documented by the upstream tool; permissions and object detail are driver and version dependent.

```bash
rdma resource show "$RDMA_DEV"
rdma resource show qp link "$RDMA_DEV"
```

The device summary and queue pair listing are different observability surfaces from cgroup resource accounting. An operator can inspect other resource classes using the applicable local manual and supported filters, but must not assume that a sum of displayed types equals the cgroup's hca_object value. Kernel services, persistent daemons, cached resources, namespace visibility and identifier lifetime can differ between the views. Resource query permissions may also limit detail.

If the command fails or returns no object information, preserve that outcome instead of asserting zero QPs. Avoid copying unrelated process identifiers or RDMA resource attributes into public reports. For diagnosis across rails, record each relevant device independently. A high reading on the rail actually selected by the job is materially different from a high reading elsewhere.

## Model headroom per device and per resource key

Suppose a staging job is projected to allocate 120 additional objects and two additional handles on its selected device. The numbers below are synthetic examples. Compute remaining margin at each applicable finite quota; use the most restrictive scope, not the largest quota. The following Python fixture illustrates that a parent may refuse the object allocation despite sufficient leaf margin.

```python
def headroom(scopes, key):
    finite = []
    for scope in scopes:
        maximum, current = scope[key]
        if maximum is not None:
            finite.append(max(0, maximum-current))
    return min(finite) if finite else None

leaf = {"handle": (8, 2), "object": (800, 300)}
parent = {"handle": (20, 8), "object": (1000, 900)}
scopes = [leaf, parent]
assert headroom(scopes, "handle") == 6
assert headroom(scopes, "object") == 100
assert headroom(scopes, "handle") >= 2
assert headroom(scopes, "object") < 120
assert headroom([{"object": (None, 500)}], "object") is None
assert headroom([{"object": (10, 11)}], "object") == 0
print("handle margin=6; object margin=100; requested objects=120; reject")
```

Executed locally on January 1, 2027:

```text
handle margin=6; object margin=100; requested objects=120; reject
```

This is arithmetic, not a reservation or allocation capability probe. Concurrent jobs change current usage. An all-unlimited chain does not establish that firmware, the driver or host memory can create arbitrary RDMA objects. The requested increments must come from observations of the actual runtime at comparable rank count, transport, connection pattern and sharing arrangement.

## Execute a release qualification on a disposable allocation

1. Capture pre-launch per-device current usage and quota across applicable cgroups, RDMA resource summary, rank environment and scheduler placement. Start with device identity and an otherwise idle test scope. Save evidence privately.
2. Run a small known-answer communication workload using the same job launcher, runtime and selected provider as production. Require expected ranks and correct exchanged data or reduction result. Verify the transport with provider-supported diagnostics; a success using a fallback path does not qualify the intended RDMA path.
3. Increase ranks or concurrent communicators through approved test steps representing the intended service. Observe task creation, runtime setup, peak usage and failure message timing separately from first useful collective. Capture results at the first failure rather than retrying indefinitely.
4. Finish the test normally and sample resource usage during cleanup and after the documented or agreed settling period. Require the next equivalent job to complete the same correctness check. If a remaining object belongs to a persistent runtime service, record its owner and expected lifecycle; do not guess it is a leak.
5. For failure recovery evidence, use a bounded disposable scheduler allocation and operator-approved cancellation. Observe scoped cleanup and repeat the same known-answer workload. Do not kill an arbitrary process, reset a device, alter the RDMA namespace or forcibly destroy queue pairs on a shared host.
6. Test the maximum approved simultaneous launch pattern, not uncontrolled connection creation. Stop at an agreed error or capacity ceiling before consuming host-wide resources.

If the job fails, RDMA quota, userspace memory locking, driver allocation and provider endpoint formation are all different hypotheses. A device quota observed at capacity during the failure strengthens the quota hypothesis but does not prove it alone if scope, identity or sample timing is unclear. Confirm a repeatable association with an approved quota-policy change only in staging; retain the old policy and restore it if the expected transition does not follow.

## Interpret outcomes without overclaiming

| Observation | Next evidence required |
|---|---|
| Quota margin collapses at intended rank scale | Confirm which resource and hierarchy limits apply; review runtime connection strategy and owner-managed admission policy. |
| Quotas have room but memory registration fails | Check the actual process memory-lock context, provider logs and the registered buffer requirements. |
| Quota usage returns to expected baseline but next launch hangs | Inspect provider progress, network path and application synchronization. |
| Usage remains elevated across repeated launches in idle scope | Assign resources to owners and preserve cleanup evidence; withhold return to service pending analysis. |
| Resource views unavailable or inaccessible | Mark the boundary unverified and request operator evidence; do not claim the absence of a resource problem. |

Changing RDMA caps in scheduler-owned groups is not part of this runbook. Use the site policy owner, staging window and configuration backup for any adjustment; avoid global resets or unbounded quotas. Size capacity for peak legitimate jobs plus documented services and coexistence, and require correctness through repeated launch and teardown.

For complementary failure domains, see [RDMA memory registration and memlock](/writing/rdma-memory-registration-memlock-context/), [bounded MPI outstanding requests](/writing/budget-outstanding-mpi-requests/), and [UCX GPU transport diagnosis](/writing/ucx-transport-gpu-memory-debugging/). Passing any one of those checks does not establish that this quota boundary is correct.

Related engineering method: [Qualify RDMA memory-window generations before recycling remote buffers](/writing/rdma-memory-window-generation-retirement-qualification/).
