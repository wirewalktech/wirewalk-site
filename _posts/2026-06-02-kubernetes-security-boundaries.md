---
title: "Kubernetes security: test admission, network policy, and storage access separately"
category: "Enterprise IT"
tags: ["Kubernetes", "NetworkPolicy", "Pod security"]
summary: "A namespace is an organizational boundary. Verify the controls that make it an access boundary."
date: "2026-06-02"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Kubernetes Security: Admission, Network and Storage Tests"
description: "Test Kubernetes admission controls, network policy and storage access separately, using allowed and denied cases to check each security boundary."
---

A namespace organizes Kubernetes workloads, but isolation depends on the controls around them. Check admission, network policy, identity and storage permissions separately: a workload can be restricted by one and still have excessive access through another.

## Define the workload's permitted behavior

Record whether the application needs privilege, host access, outbound network destinations, secrets, and persistent volumes. Start with actual requirements rather than cloning the permissions of an older deployment.

Kubernetes documents the Privileged, Baseline, and Restricted [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/). Choose and enforce an appropriate policy for the target release, with reviewed exceptions for infrastructure components that need additional privileges.

**Why "for the target release" matters.** Admission control is the boundary that has changed most between releases. The [Kubernetes v1.25 announcement](https://kubernetes.io/blog/2022/08/23/kubernetes-v1-25-release/) of August 2022 records that PodSecurityPolicy, deprecated in v1.21, was removed in that release, and that Pod Security Admission graduated to stable as its replacement. Manifests and runbooks written for the older API describe a control that a current cluster no longer has.

## Inspect the deployed objects

Using an authorized read-only Kubernetes context:

{% include terminal-figure.html key="kubernetes-security-boundaries" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the original commands</summary>

```bash
kubectl config current-context
kubectl get namespace example-app --show-labels
kubectl get networkpolicy -n example-app
kubectl get serviceaccount -n example-app
kubectl get rolebinding -n example-app
```

</details>

`example-app` is a placeholder namespace. Confirm the context before every administrative operation. These commands reveal configuration; they do not prove enforcement or effective authorization across all bindings.

## Validate network policy behavior

The Kubernetes [NetworkPolicy documentation](https://kubernetes.io/docs/concepts/services-networking/network-policies/) explains that enforcement depends on a supporting network implementation. The existence of a policy object is insufficient evidence.

In a lab namespace, run a permitted client and an unrelated client. Test the intended application port, required DNS resolution, and an outbound destination that should be denied. Include both ingress and egress expectations. Keep the tests harmless and restricted to the lab.

Do not assume policies are an ordered firewall rule list. Review their combination and selection semantics for the deployed implementation. A broad additional allow can change the intended boundary.

## Include the storage path

A pod with an authorized mount may still receive excessive filesystem permissions or access a shared dataset intended for another workload. For WEKA, PowerScale, VAST, or other CSI-backed storage, examine the storage-side identity and export/share policy as well as the Kubernetes objects.

Test a synthetic file through the application's actual container identity. Confirm both required access and denied access outside its scope. An admission policy cannot repair an overly broad storage authorization model by itself.

## Exercise rejected workloads

Use a disposable manifest that requests a prohibited capability and confirm admission rejects it. Then deploy a compliant workload and run its business transaction. Both results are necessary: a policy that rejects all work is not an acceptable application platform.

### Try it on your own system

Two checks that change nothing. The first asks the API server how a stricter level would treat the pods already running; the Kubernetes [namespace-label guide](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/) documents this server-side dry run. The second lists what the namespace's default service account may do, and needs permission to impersonate it; the first needs permission to update the namespace.

```bash
kubectl label --dry-run=server --overwrite ns example-app \
  pod-security.kubernetes.io/enforce=restricted
kubectl auth can-i --list -n example-app \
  --as=system:serviceaccount:example-app:default
```

Warnings from the first command name the existing pods that would violate `restricted`. In the second, look for verbs on secrets or wildcard resources that the workload never needed.

## Keep the evidence tied to the release

Record Kubernetes and network-plugin versions, policy objects, test identities, and expected-versus-observed results. Rerun after cluster upgrades and CNI or CSI changes. The saved manifests show what was intended; the test results show what the cluster enforced.
