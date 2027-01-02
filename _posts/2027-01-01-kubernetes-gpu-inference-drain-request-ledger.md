---
layout: post
title: "Qualify Kubernetes GPU inference drain with a request ledger"
seo_title: "Kubernetes GPU Inference Drain: Request Accounting, Retry and Graceful Termination"
description: "Test Kubernetes 1.34 GPU-serving drain behavior across in-flight streams, retry safety, endpoint transitions and logical completion accounting."
summary: "A staging procedure to distinguish disruption-budget health from correct request completion during accelerator maintenance."
date: "2027-01-01T18:32:45-05:00"
category: AI Infrastructure
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/kubernetes-gpu-inference-drain-request-ledger/
tags: [AI Infrastructure, Kubernetes, Inference, Reliability, GPUs, Operations]
content_type: Technical guide
domain: AI serving architecture
reference_topics: [ai-inference, schedulers, reliability, provisioning, observability]
---

A deployment can maintain its desired pod count while losing or duplicating in-flight inference work. GPU capacity is particularly difficult to replace quickly: a replacement may be scheduled but still be loading model weights or building runtime state. Streaming responses add another boundary. If the first part of an answer has reached a client, a new generation attempt is not always an invisible retry.

This qualification procedure targets **Kubernetes 1.34** and an approved staging workload with its own GPU allocation and client instrumentation. Kubernetes' [versioned lifecycle documentation](https://v1-34.docs.kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) explains that terminating endpoint records can remain visible, with ordinary readiness false while termination proceeds; the separate `serving` condition can describe actual serving readiness during termination. The [disruption documentation](https://v1-34.docs.kubernetes.io/docs/concepts/workloads/pods/disruptions/) describes the scope of a PodDisruptionBudget (PDB): eviction-aware voluntary disruptions, not arbitrary pod deletion or a hardware failure. Deployment rollout availability is controlled separately. Neither policy protects individual inference requests from duplication or determines when a partially delivered stream can be resumed.

## Establish a drain contract before changing anything

Declare the phases of a graceful stop: the application transitions to draining and stops admitting fresh work; already accepted work either completes within a chosen budget or is visibly terminated; the process exits after transport and accelerator work are synchronized. Implement admission refusal in the application or proxy and observe endpoint state independently. Endpoint propagation and pre-existing connections are real test variables. Do not count a Kubernetes readiness transition as proof that clients stopped reaching the old process.

A graceful deletion generally starts the termination grace clock before lifecycle-hook completion; the hook and server shutdown together must fit in the budget. Choose `terminationGracePeriodSeconds` from measured request duration, endpoint convergence and shutdown behavior on the actual serving stack, not from GPU count. An idle timeout may be necessary for abandoned streams. Use explicit request deadlines and a separate deadline for graceful termination. Ensure the server responds to the stop signal or delegates it correctly through the container entrypoint. Never use forced deletion to make graceful-test statistics look better.

For the first lab, use a single, known staging service under an owner-approved isolated test namespace, with adequate replica capacity on distinct eligible accelerator nodes and preapproved synthetic prompts. Inspect the active objects without mutating them:

```bash
kubectl version
kubectl -n "$NS" get deployment,pod,pdb -o wide
kubectl -n "$NS" get endpointslices \
  -l "kubernetes.io/service-name=$SERVICE" -o yaml
kubectl -n "$NS" get deployment "$DEPLOYMENT" -o yaml
```

Confirm the exact Kubernetes server version as well as the client, workload selectors, replacement model-ready probe, replica placement and PDB selector. Verify current available GPUs and the startup load interval; an evicted replica cannot necessarily be replaced until its allocation is freed. Exclude secret contents and customer identifiers from the test artifacts. Start from a stable baseline and do not change replica count, scheduler policy, backend configuration and drain behavior simultaneously.

## Account for logical requests and attempts separately

Assign each synthetic logical request an immutable ID and each attempt a monotonically increasing ordinal at the client or approved gateway. Join that ID only within the synthetic staging trace. Record planned launch, actual admission, attempt start and completion, first delivered token or chunk, terminal reason, and server-instance identity. A transport chunk is not necessarily a token. Distinguish server-generated completions from accepted client completions. A late success from attempt one after attempt two has been accepted is not a second successful logical request.

A retry following a lost request with no delivered body may be permitted under the application's idempotence policy, although the server may already have executed work. For a partial stream, the safe baseline is to report an interrupted operation and keep partial delivery distinct from success. Transparent resumption requires an explicit contract, sequence cursor and identical event reconstruction; text comparison alone cannot establish exactly-once delivery. The method here does not provide a distributed transaction or a retry protocol.

The following original Python 3.12.16 fixture executes a client-side state policy for two synthetic requests. No server, transport, cluster or GPU participated. It has no durable storage or concurrency implementation and assumes the caller assigns fresh increasing attempt numbers; it does not independently enforce ordinal monotonicity. Use it as an oracle for a richer integration test.

```python
state = {}
def event(request, attempt, kind):
    r = state.setdefault(request, {"active": None, "partial": False, "done": False})
    if kind == "start":
        if r["active"] is not None or r["partial"] or r["done"]:
            return False
        r["active"] = attempt
        return True
    if r["active"] != attempt or r["done"]:
        return False
    if kind == "chunk":
        r["partial"] = True
    elif kind == "lost":
        r["active"] = None
    elif kind == "complete":
        r["done"] = True
        r["active"] = None
    else:
        raise ValueError(kind)
    return True

assert event("A", 1, "start")
assert event("A", 1, "lost")
assert event("A", 2, "start")
assert not event("A", 1, "complete")
assert event("A", 2, "complete")
assert not event("A", 2, "complete")
assert event("B", 1, "start")
assert event("B", 1, "chunk")
assert event("B", 1, "lost")
assert not event("B", 2, "start")
done = sum(r["done"] for r in state.values())
assert done == 1
print(f"logical={len(state)} accepted={done}")
print("late completion, duplicate completion, partial replay: REJECT")
```

```text
logical=2 accepted=1
late completion, duplicate completion, partial replay: REJECT
```

## Exercise the actual transition

Send a repeatable, bounded trace containing short requests and a small number of long streams across all replicas. Observe each request's phase before the maintenance event. Run a control trace without disruption first. Have the staging operator use the existing eviction-aware maintenance procedure for one dedicated test node only, with a bounded timeout and agreed safety limits. Do not invoke node drain on a shared or production cluster. The [Kubernetes 1.34 drain reference](https://v1-34.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_drain/) explains cordoning and eviction; check actual other workloads and storage before such an operation. Confirm beforehand that the eviction API is supported: kubectl drain can fall back to DELETE when it is unavailable, which does not enforce PDB admission. Avoid bypass options, forced evictions, deletion of protected data or replacement of budgets to pass the test.

During the exercise continuously capture the target pod events, EndpointSlice ready, serving and terminating conditions, client attempts and replacement model-ready status. Check refused new work as well as previously admitted requests. Use independent control traces with connection reuse and new connections; service proxies may handle these differently. Compare actual offered load, logical accepted completion fraction, duplicates, interruptions, latency distributions by class and restoration of useful capacity. Separate requests that never started from those that failed in service. If the PDB blocks eviction, retain that result as a capacity or policy constraint rather than bypassing it.

A successful contract has no duplicate logical successes and no hidden partial streams; interrupted requests are counted explicitly within the pre-agreed outage envelope. Set a maintenance window ceiling and acceptable request loss/latency thresholds before testing. Do not infer adequacy from a single no-traffic drain. If replacement startup violates the envelope, prewarm validated spare capacity or lower admitted load before maintenance. Roll back the staging change using the recorded prior workload and PDB specifications; restore schedulability of the test node via the staging operator's runbook after confirming health. Stop if a non-test workload is affected.

Related tests include [Triton model-version rollout](/writing/triton-model-version-rollout-acceptance/), [inference goodput by service class](/writing/audit-inference-goodput-by-service-class/) and [GPU NUMA admission](/writing/kubernetes-gpu-numa-admission-contract/). A model can be healthy and correctly placed while interruption handling still fails.

Related engineering method: [Qualify Kubernetes readiness gates for loaded GPU workers](/writing/kubernetes-gpu-worker-readiness-gate-qualification/).
