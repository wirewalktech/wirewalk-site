---
layout: post
title: Qualify GPU replica topology spread when a rack disappears
seo_title: 'Kubernetes GPU Topology Spread: minDomains and Rack Loss'
description: Test how Kubernetes v1.32 hard spread constraints, domain eligibility and selector errors change GPU replica placement after a rack failure.
summary: A runnable policy fixture checks spread arithmetic under rack loss, GPU scarcity, a mismatched workload selector and an explicit relaxed policy.
date: "2027-01-02T02:33:32-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/kubernetes-gpu-topology-spread-domain-loss-qualification/
tags: [Kubernetes, GPU, Scheduling, Topology spread, High availability, Acceptance]
content_type: Technical guide
domain: HPC and AI workload orchestration
reference_topics: [schedulers, ai-inference, reliability, provisioning, benchmarking]
---

A replicated GPU inference service may need one healthy worker in each of three rack or power domains in normal operation, but also need sufficient available capacity to increase replica count during maintenance. These goals are related but can conflict. Kubernetes topology spread constraints can prevent concentration of replicas; a replacement that stays Pending during a domain loss may be exactly what the configured constraint requires. It is not enough to check that two remaining racks have free GPUs. The question is whether the workload's intended degraded-mode policy permits using those GPUs.

This guide addresses one Kubernetes v1.32.0 scheduler decision, not distributed training gang admission, GPU device allocation, NUMA locality, deployment controllers or availability guarantees. Kubernetes' [v1.32 release-branch topology spread documentation](https://raw.githubusercontent.com/kubernetes/website/release-1.32/content/en/docs/concepts/scheduling-eviction/topology-spread-constraints.md) specifies how maxSkew, minDomains and node inclusion policies affect the global minimum for hard spread constraints. The precise [v1.32.0 PodTopologySpread filter implementation](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.32.0/pkg/scheduler/framework/plugins/podtopologyspread/filtering.go) shows the filter tests the candidate domain's existing matching Pod count plus one only if the incoming Pod matches the selector, less the global minimum. Consult the actual Kubernetes distribution and release before using the procedure; the v1.32 docs are a source baseline, not a recommendation to deploy an outdated minor version.

## Calculate domain eligibility independently of free capacity

With whenUnsatisfiable set to DoNotSchedule, maxSkew is the allowed difference from the global minimum (for placement of the incoming Pod). If the number of eligible domains is smaller than minDomains, Kubernetes uses zero instead of the smallest existing count. When minDomains is omitted, it behaves like one. Setting minDomains to three can therefore actively prevent concentration into the two surviving racks, but it does not unconditionally require three domains before any Pod can be placed. A domain with zero matching Pods may still permit a new Pod with maxSkew equal to one; the outcome depends on all considered counts.

In the v1.32 documentation, only nodes matching the incoming Pod's node selector or affinity are considered when nodeAffinityPolicy is Honor (the default). The nodeTaintsPolicy field defaults to Ignore; Honor includes nodes without taints or with taints tolerated by the Pod for the spread calculation. Both are version-specific fields; document feature gates at the deployed version. Eligible domains are not necessarily those with unallocated GPUs, available host memory or readiness to receive a new Pod under all other scheduler filters. For example, a rack with an eligible node and zero matching replicas but no available device may still lower the minimum and cause other racks' candidates to fail. Count labels and available GPU candidates separately.

Use actual independently validated physical fault-domain labels, not manufacturer names, logical pools or GPU count as a substitute. A rack identifier should map to the operator's failure-domain inventory; shared network, coolant and power boundaries may instead need different topology constraints. Kubernetes combines multiple spread constraints with logical AND, and only considers matching Pods in the incoming Pod's namespace. It evaluates domain counts from a scheduling snapshot, not continuous service health, and changing this policy does not promise immediate rebalancing of existing Pods.

## Candidate degraded-mode policy

The following is a fragment for an isolated Pod template, not a deployable manifest. The rack and service labels are proposed site-local names; substitute only verified labels and resource requirements in a namespace you own. Run no modifications on a production cluster. The hard rule favors limiting concentration. Select the service label on the enclosing Pod template too; if the incoming Pod does not match its own selector it does not increase its domain count in the filter. This seemingly minor label mismatch can admit replicas that the policy designer expected to reject.

```yaml
metadata:
  labels:
    wirewalk.example/pool: inference-test
spec:
  nodeSelector:
    wirewalk.example/gpu-pool: validation
  topologySpreadConstraints:
  - maxSkew: 1
    minDomains: 3
    topologyKey: wirewalk.example/rack
    whenUnsatisfiable: DoNotSchedule
    nodeAffinityPolicy: Honor
    nodeTaintsPolicy: Honor
    labelSelector:
      matchLabels:
        wirewalk.example/pool: inference-test
```

The full test must include a real supported device resource request in the actual deployment; this fragment does not select a particular GPU or device plugin. If the service needs a guaranteed one-per-rack outcome, that is a separate correctness requirement not automatically guaranteed by the constraint or by a replica count.

## Run the placement-arithmetic fixture

The code below models one hard constraint using the pinned filter rule, with a precomputed dictionary of eligible-domain matching Pod counts and a separate list of domains that survive the other placement gates. It is a formula test, not an implementation of Kubernetes scheduling. It does not execute a Kubernetes cluster, simulate scoring, preemption, controller activity, scheduler cache consistency or topology-domain membership discovery. All input domain labels and counts are synthetic, intentionally limited to six small cases.

Tested in Python 3.12.16 on a local Linux host. The values are policy-model assertions and not measured cluster outcomes. Save as spread.py.

```python
# Policy arithmetic only: a single hard topology constraint.
def eligible_candidates(counts, ready, minimum, skew, self_match=1):
    assert minimum >= 1 and skew >= 1 and counts
    assert set(ready) <= set(counts)
    floor = min(counts.values()) if len(counts) >= minimum else 0
    proposals = {d: counts[d] + self_match - floor for d in ready}
    return floor, tuple(sorted(d for d, s in proposals.items() if s <= skew))

cases = [
    ("healthy", {"r1": 1, "r2": 1, "r3": 1}, ["r1", "r2", "r3"], 3, 1, 1, (1, ("r1","r2","r3"))),
    ("lost-rack", {"r1": 1, "r2": 1}, ["r1","r2"], 3, 1, 1, (0, ())),
    ("default-minimum", {"r1": 1, "r2": 1}, ["r1","r2"], 1, 1, 1, (1, ("r1","r2"))),
    ("empty-but-ineligible-gpu", {"r1": 1, "r2": 1, "r3": 0}, ["r1","r2"], 3, 1, 1, (0, ())),
    ("selector-mismatch", {"r1": 1, "r2": 1}, ["r1","r2"], 3, 1, 0, (0, ("r1","r2"))),
    ("relaxed-skew", {"r1": 1, "r2": 1}, ["r1","r2"], 3, 2, 1, (0, ("r1","r2"))),
]
for name, counts, ready, minimum, skew, self_match, expected in cases:
    result = eligible_candidates(counts, ready, minimum, skew, self_match)
    assert result == expected, (name, result, expected)
    print(f"{name}: floor={result[0]} candidates={','.join(result[1]) or 'none'}")
```

```console
$ python spread.py
healthy: floor=1 candidates=r1,r2,r3
lost-rack: floor=0 candidates=none
default-minimum: floor=1 candidates=r1,r2
empty-but-ineligible-gpu: floor=0 candidates=none
selector-mismatch: floor=0 candidates=r1,r2
relaxed-skew: floor=0 candidates=r1,r2
```

Notice the distinction between the lost-rack and empty-but-ineligible-GPU conditions: they both block placement for different reasons. In the latter, the empty third domain counts toward eligibility but has no feasible resource fit; it still produces a floor of zero. In the former, the floor is zero because minDomains is unmet. Removing minDomains changes only the lost-domain floor; a present empty domain would still constrain the remaining racks. A relaxed skew of two is a hypothetical availability choice that permits greater concentration here; it is not a universal fix.

| Scenario | What the test operator should check |
| --- | --- |
| Healthy domain set | Eligible domain count, matching Pod inventory and at least one feasible GPU candidate |
| Rack absent from eligibility | Global floor becomes zero; expected concentration limit may block additional replicas |
| Empty but GPU-exhausted rack | Domain still eligible under the spread criterion, but unavailable to resource-fit filters |
| Wrong incoming label | Incoming Pod count increment absent, causing the spread guarantee to differ from the intended policy |
| Explicit degraded policy | Review increased concentration and expected throughput under a second failure |

## Qualify with a disposable pool

First inspect the actual scheduler version, feature-gate policy, workload selectors and node inventory. The read-only commands below are proposed for an authorized staging cluster; they were not run here.

```bash
kubectl version
kubectl get nodes -L wirewalk.example/rack,wirewalk.example/gpu-pool
kubectl get node -o json
kubectl -n validation get pods -o wide --show-labels
kubectl -n validation get events --sort-by=.lastTimestamp
```

Do not publish raw inventory containing private host names or addresses. Map node membership and taints/tolerations to the modeled domain set, including nodes missing topology labels. Review allocatable and currently reserved devices with the provider's approved observability path. Allocate a small synthetic service with a known answer request, approved GPU requests, distinct control namespace and dedicated capacity. Validate that the desired selector matches all intended replicas and no unrelated workload in that namespace. Check GPU and host resource eligibility independently; zero apparent utilization is not free capacity.

With the staging maintainers' permission, use only dedicated test resources to exercise the healthy placement, a test inventory with fewer eligible domains, and a GPU-unavailable eligible domain. Do not manufacture rack failure by draining shared nodes, changing real taints/affinity, labeling production hardware, or interrupting running jobs. Submit a candidate test replica on each snapshot and verify expected Pending reason or admitted placement. Scheduler events are observations, not the proof by themselves; capture the matching Pod count, eligible domains, incoming selector, actual assigned node or failed candidate set, and corroborate with limits and other filters. Warn that events are time-dependent and multiple blockers may coexist. Verify service correctness and request continuity separately from replica placement.

Decide before the failure trial whether strict concentration or degraded throughput has precedence, and identify how long the strict contract may leave replicas Pending. Under a different approved template, validate the relaxed behavior and failure containment; do not silently mutate existing topology policy just to clear a Pending condition. Roll back by reverting the isolated test deployment to the known template and removing only resources created for the test. Retain the original manifest and scheduler identity. If labels, inclusion policies or resource-fit data differ between runs, keep them as separate test cohorts.

Related boundaries include [Kubernetes CPU and GPU NUMA admission](/writing/kubernetes-gpu-numa-admission-contract/), which tests placement inside a node, [inference drain request accounting](/writing/kubernetes-gpu-inference-drain-request-ledger/), and [capacity by failure domain](/writing/size-hpc-capacity-by-failure-domain/). A successful scheduler predicate is one piece of a service recovery acceptance, not a measured availability target.

Related engineering method: [Qualify GPU placement with Kubernetes local persistent volumes](/writing/kubernetes-local-pv-delayed-binding-gpu-admission/).
