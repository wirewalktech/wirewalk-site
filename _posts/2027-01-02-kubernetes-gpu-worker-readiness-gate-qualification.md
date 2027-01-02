---
layout: post
title: Qualify Kubernetes readiness gates for loaded GPU workers
seo_title: 'Kubernetes GPU Serving: Model Readiness and EndpointSlice Admission'
description: Validate whether the current GPU pod has loaded its intended model before considering its service endpoint eligible for workload admission.
summary: A version-scoped Kubernetes v1.34 guide and executed synthetic policy fixture separate container readiness, custom model verification, endpoint state and pod identity.
date: "2027-01-02T03:31:25-05:00"
category: Kubernetes
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/kubernetes-gpu-worker-readiness-gate-qualification/
tags: [Kubernetes, GPU, Model serving, Readiness gates, EndpointSlice, Acceptance]
content_type: Technical guide
domain: AI infrastructure and service admission
reference_topics: [schedulers, ai-inference, accelerators, reliability, benchmarking]
---

A replacement inference worker can hold its accelerator allocation and respond to a runtime health check before it has loaded the exact model revision, synchronized its weights or passed a reference request. If the service begins routing requests as soon as the process responds, availability and placement may be technically successful while its useful capacity remains unavailable. A controller that writes a custom readiness condition can provide an additional admission boundary, but the condition, pod identity and endpoint state must all agree. A replacement pod sharing the old one's logical role is not the same runtime generation.

In Kubernetes v1.34, the official [Pod lifecycle documentation](https://v1-34.docs.kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) describes readiness gates as additional Pod conditions. A pod can be judged ready only if its containers are ready and every named custom readiness condition is true; an absent custom condition is treated as false. The [EndpointSlices documentation](https://v1-34.docs.kubernetes.io/docs/concepts/services-networking/endpoint-slices/) distinguishes ready, serving and terminating endpoint conditions. The ready condition ordinarily represents serving and not terminating, except that a Service configured to publish not-ready addresses reports ready differently. Kubernetes does not itself understand the validation requirements of every GPU model. A controller and the workload must implement that application-specific evidence contract.

For requests already accepted at retirement, see the [GPU inference drain request ledger](/writing/kubernetes-gpu-inference-drain-request-ledger/). This guide addresses initial and replacement admission, not measured throughput or graceful drain.

## Make the model identity explicit

For a chosen serving stack, define the model revision, runtime image digest, precision, accelerator profile and required reference correctness. Determine how the runtime establishes model load completion versus process liveness. The readiness gate should represent the scoped result of that validation and not merely duplicate a TCP port-open probe. If a model revision cannot be identified reliably through the deployment and runtime evidence, resolve that gap before assigning the condition true.

Use a custom condition name controlled by your organization; the fictional gate below is for illustration only. In a disposable test Pod template, the v1.34 field has the following shape:

```yaml
spec:
  readinessGates:
    - conditionType: hpc.example/model-verified
```

This is a fragment, not a complete Pod manifest. Keep the normal readiness probe and resource request. A custom readiness condition may be updated through the Kubernetes API by a suitable controller using the Pod status interface. Limit its permissions to the intended workload and namespace under your authorization policy. Do not grant broad status permissions to arbitrary inference workers merely to make an experiment pass. The controller must handle pod replacement and distinguish the immutable Pod UID from a reused name or service selector. The old pod having passed its own validation says nothing about a newly started pod.

| Observed state | Admission meaning |
| --- | --- |
| Pod is Running | Lifecycle phase; not proof of application readiness |
| ContainersReady true | Existing container readiness condition has passed |
| Custom model gate true | Controller has asserted its own verification scope |
| Pod Ready true | Kubernetes has recognized readiness for that pod |
| EndpointSlice matching current Pod UID is serving, ready, not terminating | Explicit endpoint condition and identity evidence under this guide's conservative policy |
| Reference request and capacity validation pass | Tested application correctness and measured workload scope, separate from readiness metadata |

A status condition is not permanent proof of model integrity. For example, a runtime may fail after its controller records readiness. Ensure that readiness probes reflect real application availability, and that the controller invalidates its condition when it detects that the verified model instance is no longer serving the assigned generation. Define how status freshness and controller unavailability are handled. A pod UID is stable across container restarts in the same Pod, so a changed container attempt or model instance needs its own identity too. The UID alone cannot prove that the previous verification still applies after a restart. Controller invalidation can lag, so require a runtime readiness probe that independently rejects the current not-yet-verified model instance after an intra-Pod container restart. A custom gate alone cannot provide atomic re-verification; fail the restart control if the new instance becomes ready on a retained condition before its own validation.

## Local policy decision fixture

The following Python 3.12.16 fixture was executed locally without Kubernetes access. It models named conditions and an endpoint target reference as structured synthetic records derived from the v1.34 concepts. It tests an intentionally stricter acceptance policy than Kubernetes routing semantics: the test requires explicit ready and serving true and terminating false. It rejects unspecified fields rather than interpreting default behavior, and it requires the endpoint's target UID to match the pod being evaluated. This is an acceptance policy example for recorded evidence, not an implementation of kube-proxy, the kubelet, an EndpointSlice controller or the Kubernetes API machinery.

Save as readiness.py. Every synthetic case contains a deterministic expected outcome. The expected good case represents successful external model verification and coherent Kubernetes state, not an actual loaded model.

```python
GATE = "hpc.example/model-verified"
UID = "fixture-uid-7"

def inspect(pod, endpoint):
    if pod["metadata"]["uid"] != endpoint["targetRef"]["uid"]:
        return "generation identity mismatch"
    conditions = {c["type"]: c["status"]
                  for c in pod["status"]["conditions"]}
    if conditions.get("ContainersReady") != "True":
        return "containers not ready"
    if conditions.get(GATE) != "True":
        return "model gate not verified"
    if conditions.get("Ready") != "True":
        return "Pod Ready not observed"
    ep = endpoint["conditions"]
    if ep.get("terminating") is not False:
        return "termination absent or active"
    if ep.get("ready") is not True or ep.get("serving") is not True:
        return "endpoint not expressly ready and serving"
    return "admit"

def pod(gate, ready):
    statuses = [("ContainersReady", "True"), ("Ready", ready)]
    if gate is not None:
        statuses.append((GATE, gate))
    return {"metadata": {"uid": UID}, "status": {
        "conditions": [{"type": k, "status": v} for k, v in statuses]}}

def endpoint(ready, serving, terminating, uid=UID):
    return {"targetRef": {"uid": uid},
            "conditions": {"ready": ready, "serving": serving,
                           "terminating": terminating}}

cases = [
    ("missing gate", pod(None, "False"), endpoint(False, False, False),
     "model gate not verified"),
    ("ready only", pod("True", "False"), endpoint(False, False, False),
     "Pod Ready not observed"),
    ("old worker", pod("True", "True"),
     endpoint(True, True, False, "fixture-old"), "generation identity mismatch"),
    ("termination", pod("True", "True"), endpoint(False, True, True),
     "termination absent or active"),
    ("unspecified conditions", pod("True", "True"), endpoint(None, None, False),
     "endpoint not expressly ready and serving"),
    ("verified current worker", pod("True", "True"), endpoint(True, True, False),
     "admit"),
]
for label, p, ep, expected in cases:
    outcome = inspect(p, ep)
    assert outcome == expected
    print(f"{label}: {outcome}")
```

```console
$ python readiness.py
missing gate: model gate not verified
ready only: Pod Ready not observed
old worker: generation identity mismatch
termination: termination absent or active
unspecified conditions: endpoint not expressly ready and serving
verified current worker: admit
```

The negative cases isolate separate missing evidence. The final case passes the policy, but not a single GPU was allocated or tested.

A real collector must additionally check the Service's configured publish-not-ready behavior, endpoint address and port, namespace, selector or controller ownership, target kind and current workload topology. The synthetic model assumes these contextual checks have already succeeded. Reject stale data instead of assuming simultaneous observations from separate API objects; an actual API read sequence operates on asynchronous controllers and status transitions. Repeat observations until a defined bounded stabilization interval and retain the evidence from each collection.

## Staging acceptance procedure

Use Kubernetes v1.34 on an isolated test cluster and the specific serving-runtime release intended for deployment. For a later minor release, verify its versioned documentation and behavior before treating the result as applicable. Use an already authorized read-only kubeconfig for the isolated namespace; the following client observations are illustrative and were not executed here. Replace the namespace, Pod and Service values with the disposable workload names and verify the selected context before issuing commands.

```bash
kubectl config current-context
kubectl -n gpu-readiness-test get pod candidate -o json
kubectl -n gpu-readiness-test get service inference -o json
kubectl -n gpu-readiness-test get endpointslice \
  -l kubernetes.io/service-name=inference -o json
```

Capture the Pod UID, readiness gate specification, container status, condition values and relevant observation times. Inspect the Service for publishNotReadyAddresses and ensure the routing behavior under test is compatible with an explicit readiness boundary; do not enable it as a workaround for a failed model gate. Record all relevant EndpointSlices rather than reading one randomly named slice. A headless or differently configured Service requires validation of its own client discovery path.

First demonstrate that the candidate is not admitted when its container readiness has passed but the custom verification remains missing or false. Then complete the documented model staging and execute a bounded known-input reference request through the approved isolated validation pathway, not through production routing. Verify the expected model and runtime identity in the controller's evidence. Let the intended controller assert readiness, and observe the corresponding Pod and endpoint state transitions. Repeat with a deliberately mismatched model revision or failed reference result, ensuring the admission controller declines to assert the gate.

Test another replacement with the same logical deployment identity but a different Pod UID, and one controlled container restart without replacing the Pod to check that stale verification does not persist unnoticed. Capture the bounded time from allocation to runtime load, validation, Pod readiness and routing eligibility separately if measuring cold start. The fixture does not measure those intervals; staging results must identify the actual accelerator and model configuration, request semantics, baseline and sample count.

## Release rule and recovery

Require the positive model and identity checks, the documented readiness semantics and all negative controls before adding a worker cohort to an admitted serving pool. Ensure the actual client or proxy honors the endpoint state and does not continue selecting an unready candidate. Readiness metadata does not retroactively cancel requests already in flight, and transient controller convergence is not an excuse to silently bypass validation.

If the test fails, leave the candidate out of the approved traffic path. Stop only the disposable rollout according to its validated deployment procedure; restore the previously qualified Pod template, controller image and routing configuration, and confirm readiness and correctness for the restored workers. Never set a custom condition true just to clear pending readiness. A blocked test worker is a useful result because it exposes unverified capacity before deployment. Record this fixture as a local policy check and the real Kubernetes exercise separately as unexecuted until an authorized isolated run produces evidence.

Related engineering method: [Qualify Kubernetes Indexed Job failures before publishing a scientific dataset](/writing/kubernetes-indexed-job-partial-result-qualification/).
