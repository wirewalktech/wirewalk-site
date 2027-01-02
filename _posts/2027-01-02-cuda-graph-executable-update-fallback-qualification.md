---
layout: "post"
title: "Qualify CUDA executable graph updates and fallback generations"
seo_title: "CUDA Graph Update: Topology and Reinstantiation Qualification"
description: "Test CUDA 12.8 executable graph updates against topology, node pairing, correctness and safe reinstantiation fallback before deployment."
summary: "A bounded CUDA graph update plan separates mutable kernel parameters from structural changes and verifies that rejected updates cannot silently launch the wrong generation."
date: "2027-01-02T01:31:56-05:00"
category: "GPU Infrastructure"
author: "Wirewalk Editorial"
author_url: "/writing/"
permalink: "/writing/cuda-graph-executable-update-fallback-qualification/"
tags: ["CUDA", "GPU", "Graph Update", "Reliability", "Benchmarking"]
content_type: "Technical guide"
domain: "GPU and accelerator systems"
reference_topics: ["accelerators", "parallel-programming", "ai-inference", "benchmarking", "reliability"]
---

A native CUDA service can use one instantiated graph repeatedly to reduce launch overhead. CUDA also provides APIs to modify an executable graph, avoiding repeated instantiation under supported changes. The risk is not merely that an update is rejected: it is that the caller launches a generation that no longer corresponds to the requested operation and continues to publish valid-looking output. An application that rebuilds correctly but records rebuild time only in selected samples can also misreport the performance of graph updates.

This guide scopes the proposed hardware procedure to the single-device host-launched CUDA 12.8.1 Runtime API. Consult the [Graph Management API](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-runtime-api/group__CUDART__GRAPH.html) and the [Programming Guide sections on updating instantiated graphs](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-c-programming-guide/index.html#updating-instantiated-graphs). No native CUDA execution occurred in preparing the article. The local model is only a conservative service policy and arithmetic oracle. This is a different problem from managing the fixed input and output buffers of a PyTorch CUDA Graph.

## Separate source specification, executable and submitted work

A CUDA graph specifies nodes and dependency edges. Instantiating the source produces an executable graph that can be launched. Destroying the source does not terminate already submitted work. Hosts must instead retain the resources referenced by each live launch until that work is complete. A new executable must not inherit the old generation's ownership record simply because its handle is assigned to the same host variable.

The runtime exposes individual executable-node parameter changes and whole-graph update via `cudaGraphExecUpdate`. Whole-graph update requires corresponding topology and compatible changes to the node parameters. The programming guide also describes deterministic pairing rules involving the order of APIs that add or manipulate dependencies, dependency arrays and sink nodes. Equality of a coarse operation count is insufficient. A graph with the same number of nodes and edges can order the two inputs differently. Even matching typed topology does not predict API acceptance when, for example, a function change or an allocation-context change is unsupported.

In this release, the runtime API signature is `cudaGraphExecUpdate(exec, candidate, &info)`, where the third argument is a pointer to `cudaGraphExecUpdateResultInfo`. Check the API return code and result field. Older examples using separate error-node and result pointers should not be copied blindly into a 12.8 build. Log the symbolic update result and application node role where the runtime supplies an error node. Do not rely on error node availability for every reason code. Reinstantiating a separate candidate after a rejected update is a valid fallback, but should not be reported as a successful update.

| Requested change | First-stage policy | Qualification evidence |
|---|---|---|
| Ordinary scalar change in same kernel | Attempt update after drain | Runtime success and exact fresh result |
| Newly requested output copy node | Instantiate separately | New graph and output verified |
| Swapped dependency array declaration | Rebuild conservatively | Deterministic ordered signature mismatch |
| Different memory allocation context in copy | Do not assume update | Follow API restrictions; rebuild with compatible resources |
| In-flight generation | Drain before mutation | Completion record and isolated result ownership |
| Unknown runtime error | Quarantine candidate | Preserve previous accepted configuration and error evidence |

The service policy intentionally accepts fewer changes than the runtime might support. A rejected policy change is not evidence that CUDA lacks the corresponding feature.

## Local fixture: reject ambiguous generations

Save this script as `graph_update.py`. Logical role names are stable across plans; the ordered tuples are an application admission signature, not a reconstruction of CUDA node-pairing internals. The arithmetic oracle uses exact integers and an asymmetric vector. Distinct request values mean old and new generations cannot pass the same check.

```python
# Independent graph-generation policy model, not a CUDA implementation.
def signature(nodes):
    return tuple((role, kind, tuple(deps)) for role, kind, deps in nodes)

base = [("load", "copy", ()), ("scale", "kernel", ("load",)),
        ("shift", "kernel", ("load",)),
        ("join", "kernel", ("scale", "shift"))]
reordered = base[:-1] + [("join", "kernel", ("shift", "scale"))]
extended = base + [("write", "copy", ("join",))]
def decide(proposed, runtime_accepts, in_flight):
    if in_flight:
        return "drain"
    if signature(base) != signature(proposed):
        return "instantiate separately"
    return "update" if runtime_accepts else "instantiate separately"

for label, nodes, accepts, live, wanted in (
    ("scalar", base, True, False, "update"),
    ("edge order", reordered, True, False, "instantiate separately"),
    ("extra output", extended, True, False, "instantiate separately"),
    ("driver rejection", base, False, False, "instantiate separately"),
    ("busy generation", base, True, True, "drain"),
):
    result = decide(nodes, accepts, live)
    assert result == wanted
    print(label + ":", result)

# Independent known-value work; updated scalar must alter fresh results.
prior = tuple(2*x+3 for x in [2, 7, -3])
changed = tuple(5*x+3 for x in [2, 7, -3])
assert prior == (7, 17, -3) and changed == (13, 38, -12)
print("old and new:", prior, changed)
```

```console
$ python graph_update.py
scalar: update
edge order: instantiate separately
extra output: instantiate separately
driver rejection: instantiate separately
busy generation: drain
old and new: (7, 17, -3) (13, 38, -12)
```

The runtime verdict in this fixture is an invented boolean input. It represents the requirement to check the real API call in the native qualification, not a result that has been measured. The edge-order rejection demonstrates an application policy; it does not imply that this exact pair of graphs would fail every driver build.

## Native staging protocol

Use an isolated allocation on a compatible NVIDIA GPU with CUDA 12.8.1 toolkit, validated driver and the intended runtime library. Confirm physical GPU UUID, host driver, actual runtime version, and exact executable digest. The following are proposed inventory commands, not executed here:

```bash
nvidia-smi --query-gpu=uuid,name,driver_version --format=csv
nvcc --version
```

Create a small source graph using the explicit graph API (rather than stream capture for this first test), with an input-copy node, independent scale and shift kernels, and a join kernel which combines both branches. Use disjoint intermediate buffers and known exact arithmetic, for example `2*x+3` for a baseline with integer-representable FP32 values. Choose a declared CUDA memory kind and allocation context for each copy operand. Record the graph node roles, types, ordered dependency declarations, buffer identifiers, dimensions and kernel parameters; use real dependency handles, not the role labels themselves in the CUDA call.

Instantiate the baseline using the checked installed CUDA API and launch in one explicit stream. Sync that stream, copy out results with an ordered operation and verify every value against the CPU oracle. Test the changed scalar (`5*x+3`) with fresh inputs as a second request. Build a source graph of the same typed topology with the same API-call ordering and only the supported kernel parameter difference. Drain the current executable and call the update API. The outline below is pseudocode, not a complete compilable CUDA program:

```text
accepted = instantiate(source_A)
launch accepted; synchronize; validate known answers for A
candidate = construct_source_B_in_identical_node_and_edge_order()
require all launches using accepted and its buffers retired
status, result_info = cudaGraphExecUpdate(accepted, candidate)
if status == cudaSuccess and result_info.result == cudaGraphExecUpdateSuccess:
    mark updated execution identity B provisionally
    launch updated executable and validate all B outputs
else:
    retain error context and never count the attempt as an accepted update
    instantiate separate disposable candidate B and validate with fresh buffers
publish B's generation only when validated
```

A successful mutation changes the executable; to roll back from a later correctness failure, retain the verified source/binary/parameter manifest and create a fresh A executable, or retain a separate already-qualified A executable with its own buffers. Do not call the same mutated handle A. A conservative first implementation always drains prior launches and serializes access to graph objects, rather than trying concurrent mutation. Test actual policy with the documentation's graph thread-safety constraints. Allocate no unbounded graph cache; cap outstanding candidate memory and maintain one known-good baseline.

Run negative probes in isolated bounded processes: a candidate with an added terminal copy, a changed dependency declaration and a supported structural fallback. Never intentionally pass out-of-range pointers or invalid device resources just to obtain an error. On a structural candidate the policy may avoid the API entirely; if testing an expected supported error return explicitly, verify all resource preconditions first and keep that result separate. Log skipped policy attempts, update success, runtime rejection, independent rebuild and failed correctness as distinct outcomes.

## Interpretation and rollback

Compare three configurations over the same request sequence: ordinary uncaptured launches, graph creation/instantiation at each change, and qualified update/rebuild policy. Capture host update or build time, device work interval and end-to-end validated response latency. Include the first request and rejected update+build time in end-to-end observations. A steady-state graph replay measurement without update activity cannot support a claim about highly variable request paths. Report the distribution by change class and accepted request count, not just a single best mean. Record peak reserved buffers/executables while draining and replacing generations, because caching graphs can consume memory even if request arithmetic is cheap.

Release only when every accepted generation has matching output, bounded resources, preserved rollback configuration and separate accounting for updates and rebuilds. Stop new staging admissions on timeout, unexpected API errors or correctness mismatch, drain if safely possible and clean up within the owned allocation. Restore independent known-good instantiated graph or ordinary launch fallback; don't reset a device used by another tenant. Retest earlier known-answer cases before re-enabling optimization. A compatible graph update is a latency optimization, never a substitute for the original correctness contract.

## Related engineering guides

- [PyTorch CUDA Graph replay buffer contract](/writing/pytorch-cuda-graph-replay-buffer-contract/)
- [CUDA event timing and generation boundaries](/writing/cuda-event-timing-generation-qualification/)
- [CUDA fat binary generation admission test](/writing/cuda-fatbin-generation-admission-test/)
