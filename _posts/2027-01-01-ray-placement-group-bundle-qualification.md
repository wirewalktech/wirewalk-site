---
layout: post
title: "Qualify Ray GPU worker placement groups by bundle feasibility"
seo_title: "Ray GPU Placement Groups: Strict Pack, Spread and Bundle Validation"
description: "Test Ray placement-group feasibility and actual worker assignments before choosing GPU locality or node separation for distributed AI workloads."
summary: "A placement acceptance procedure that distinguishes aggregate cluster capacity from legal bundle assignments and verifies reserved worker locality."
date: "2027-01-01T16:39:08-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ray-placement-group-bundle-qualification/
tags: [AI Infrastructure, Ray, GPUs, Distributed Systems, Scheduling, Benchmarking]
content_type: Technical guide
domain: AI workload scheduling
reference_topics: [ai-training, accelerators, schedulers, networking]
---

A cluster can advertise enough GPUs for a distributed workload without being able to place its requested set of workers together. Sometimes the node-level resources are fragmented. Sometimes a placement request expresses a topology requirement that the free inventory cannot satisfy. A provisioning or scheduling team needs to test the bundle contract before attributing a pending workload to Ray, the network, or the underlying cluster scheduler.

This guide targets **Ray 2.48.0**, with the [tagged placement-group guide](https://github.com/ray-project/ray/blob/ray-2.48.0/doc/source/ray-core/scheduling/placement-group.rst) as the source for strategies, placement API and state inspection. Strict packing places all bundles on one node; strict spreading puts each bundle on a separate node. The non-strict counterparts prefer, rather than require, those arrangements. Placement groups provide joint resource reservation across bundles, but neither node placement nor reservation alone certifies GPU peer access, NIC locality or workload throughput. The local fixture below checks resource arithmetic only; no Ray cluster or GPU work was executed.

## Define whether locality is a constraint or a preference

Describe each worker's full resource demand, not just its GPU allocation. A worker that requests one GPU and two logical CPUs cannot use a free GPU stranded on a node without available declared CPUs. Inventory *available* resources on each test node, including existing reservations. Also record accelerator type, device memory, CPU socket and NIC topology outside Ray; a GPU resource unit is a scheduling declaration, not an automatic topology guarantee.

For a two-worker experiment with one GPU and one CPU per worker:

- Choose `STRICT_PACK` when both workers must reside on the same Ray node, for example to test an intended intra-node communication path.
- Choose `STRICT_SPREAD` when there must be two distinct Ray nodes, for example to exercise an inter-node communication path.
- Choose `PACK` or `SPREAD` when locality or separation is only a preference; record actual placement and never score a soft placement as proof of the strict topology.

Strict spreading refers to nodes, not independent rack, power, network or storage failure domains. Strict packing on a heterogeneous accelerator node does not even establish equal memory or shared high-speed links. Verify those properties separately.

## Prove feasibility using a small known-answer problem

Aggregate counts obscure fragmentation. Two synthetic inventories both contain four CPU units and two GPU units. In the first, one node owns both free GPU units; in the second, they sit on different nodes. Enumerating placements gives a useful independent test oracle.

This local fixture is an intentionally tiny exhaustive search, not a model of all Ray placement rules, fractional resources, scheduler state, autoscaling or device assignments. Each node starts with free CPU/GPU counts, and each of two workers needs one of each.

```python
from itertools import product

inventory = {
    "packed": [(2, 2), (2, 0)],
    "split": [(2, 1), (2, 1)],
}

def feasible(nodes, spread):
    result = []
    for assignment in product(range(len(nodes)), repeat=2):
        if (len(set(assignment)) == 2) != spread:
            continue
        used = [assignment.count(n) for n in range(len(nodes))]
        if all(count <= min(cpu, gpu)
               for count, (cpu, gpu) in zip(used, nodes)):
            result.append(assignment)
    return result

for name, nodes in inventory.items():
    pack = feasible(nodes, spread=False)
    spread = feasible(nodes, spread=True)
    assert (bool(pack), bool(spread)) == (
        (True, False) if name == "packed" else (False, True)
    )
    print(f"{name}: strict_pack={pack} strict_spread={spread}")
```

```text
packed: strict_pack=[(0, 0)] strict_spread=[]
split: strict_pack=[] strict_spread=[(0, 1), (1, 0)]
```

A pending strict-spread reservation does not prove missing aggregate GPUs. This simple shortage would be resolved only by releasing, provisioning or requesting resources that permit a valid assignment, or by changing the workload's explicit topology requirement after review.

## Validate placement on an approved staging cluster

Use the existing isolated Ray 2.48.0 test cluster only if it was explicitly assigned for this experiment. Confirm the version, active node inventory, resource reservations and autoscaler policy; do not cause paid provisioning or modify a production cluster. Run with an approved endpoint provided in `RAY_TEST_ADDRESS`, not on an implicitly discovered production scheduler. The following proposed test uses remote functions to inspect bundle worker assignment. It makes no CUDA calls, performs no training and should be run only after verifying the target address and approval.

```python
import os
import ray
from ray.util.placement_group import placement_group, remove_placement_group
from ray.util.scheduling_strategies import PlacementGroupSchedulingStrategy

address = os.environ["RAY_TEST_ADDRESS"]
assert address and address != "auto"
assert ray.__version__ == "2.48.0"

@ray.remote(num_cpus=1, num_gpus=1)
def inspect_worker(bundle_index):
    return {
        "bundle": bundle_index,
        "node": ray.get_runtime_context().get_node_id(),
        "ray_gpu_ids": ray.get_gpu_ids(),
    }

strategy = "STRICT_PACK"  # repeat separately with STRICT_SPREAD
ray.init(address=address)
pg = None
try:
    pg = placement_group(
        [{"CPU": 1, "GPU": 1}, {"CPU": 1, "GPU": 1}],
        strategy=strategy,
    )
    ray.get(pg.ready(), timeout=60)
    refs = [
        inspect_worker.options(
            scheduling_strategy=PlacementGroupSchedulingStrategy(
                placement_group=pg, placement_group_bundle_index=i
            )
        ).remote(i)
        for i in range(2)
    ]
    rows = ray.get(refs, timeout=60)
    assert {r["bundle"] for r in rows} == {0, 1}
    assert all(len(r["ray_gpu_ids"]) == 1 for r in rows)
    assert len({r["node"] for r in rows}) == (
        1 if strategy == "STRICT_PACK" else 2
    )
    print(rows)
finally:
    if pg is not None:
        remove_placement_group(pg)
    ray.shutdown()
```

In the approved environment, inspect `ray status` and `ray list placement-groups --detail` against that same cluster before, during and after the run. Check the installed CLI's address options for the relevant cluster connection. A readiness timeout may indicate fragmentation, unavailable node resources, provisioning delay or another scheduler condition; preserve the placement group ID, state and inventory rather than claiming an exact cause from a timeout alone. Removal is asynchronous; confirm that the test reservation has stopped holding resources before starting the next test.

Bundle indexes are explicit in the sample because reserving the group does not automatically attach arbitrary subsequent tasks. Nested tasks or actors need their own scheduling strategy or explicitly configured child-task capture. For a real long-running actor deployment, inspect those actors separately rather than assuming the short test tasks prove their placement.

## Separate the placement pass from the performance pass

The first pass requires two successful inspections, one GPU assignment per worker, unique bundle identities, and the correct node cardinality. Ray GPU identifiers are logical assigned resource IDs, whose interpretation depends on visibility and worker environment. Inspect device UUID and CPU/PCIe/NIC topology inside worker contexts using approved read-only diagnostics; compare actual identities with the physical inventory and allocation. Do not equate the same logical GPU ID on different nodes with the same hardware device.

A second pass runs the actual distributed operation with the intended placement strategy, collective backend and input data. Confirm rank-to-worker association, communication correctness, collective completion and workload step output; record physical GPU/fabric topology, collective timings, step-rate variability and worker failure/retry behavior. Use repeat trials with matched allocations, resource limits and no competing reservations. A separate workload recovery pass must demonstrate the behavior the application promises after worker failure; a placement group is not a universal distributed correctness or recovery protocol.

Accept strict placement when the required node arrangement is verified and the resource distribution is sustainable for the planned workload. If utilization or start latency is poor, compare soft policies only when the communication or failure-domain contract permits them. To roll back, restore the incumbent bundle manifest, terminate only the test driver and its owned reservation, and verify cleanup. Never stop the shared Ray service or remove another team's placement group.

See [HPC allocation budgets and placement](/writing/share-hpc-allocation-budgets-keep-placement-specific/) for broader architectural constraints; [training acceptance across matched runs](/writing/audit-training-acceptance-across-matched-runs/) defines comparable progress.
