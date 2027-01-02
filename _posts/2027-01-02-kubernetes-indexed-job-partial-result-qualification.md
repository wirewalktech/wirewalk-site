---
layout: post
title: Qualify Kubernetes Indexed Job failures before publishing a scientific dataset
seo_title: 'Kubernetes 1.36 Indexed Jobs: Retry and Partial Result Gates'
description: Test per-index retry exhaustion, failure thresholds and scientific manifest admission independently of Pod counts.
summary: A bounded Python failure ledger and Kubernetes 1.36 target test plan distinguish successful shards, exhausted indices, final Job status and a publishable result set.
date: "2027-01-02T04:35:38-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/kubernetes-indexed-job-partial-result-qualification/
tags: [HPC, Kubernetes, Indexed Jobs, Scientific computing, Retry, Acceptance]
content_type: Technical guide
domain: Scientific batch orchestration and partial results
reference_topics: [schedulers, applications, reliability, benchmarking]
---

Independent weather realizations, parameter sweeps, preprocessing shards and simulation ensembles are often natural fits for a Kubernetes Indexed Job. Each index represents a known unit of work, and some may fail without requiring the others to stop. The resulting set of successful Pods is not necessarily a complete dataset. A workflow that publishes its ensemble on the strength of a successful Pod count, or immediately interprets an error threshold as dataset quality, can silently omit difficult cases and bias the result.

The [Kubernetes v1.36 Job concepts documentation](https://v1-36.docs.kubernetes.io/docs/concepts/workloads/controllers/job/) explains retry limits per index, stable from v1.33. Setting backoffLimitPerIndex allows the controller to track Pod failures independently for Indexed Jobs with the Never restart policy. With a limit of one, the second accounted failure exhausts that index under the simple policy used here. The Job's failedIndexes records exhausted indices, and completedIndexes describes successful ones. Other indices need not be stopped merely because one index has exhausted its allowance. The optional maxFailedIndexes terminates execution when the failure count exceeds that threshold; it is not a target success count.

When execution is finished, a Job with any failed indices can still be marked Failed even if every other index ran successfully. This guide uses no successPolicy, customized podFailurePolicy, deadlines or external controller. Those features require their own acceptance cases.

## Separate scheduling identity from scientific acceptance

Specify a finite expected set of logical indices before launch. Each worker reads its assigned index and uses it to identify an immutable workload configuration, such as a dataset partition or a parameter record. It should also record the Job UID and an attempt identity in the result. Merely naming an output by index risks overwriting the output of an earlier attempt or misattributing output from a prior Job with the same name.

A Pod can be retried and in some circumstances more than one Pod can be launched for the same completion index. Kubernetes accounts successful completion by index, but the application needs its own policy for side effects and retry-safe publication. One solution is a staging area for immutable per-attempt results and a single separately controlled manifest carrying accepted artifacts. Preserve disqualified attempts for debugging through a bounded retention policy. Avoid destructive cleanup by workers that do not own the canonical manifest.

| Signal | Appropriate interpretation |
| --- | --- |
| Pod succeeded | Container execution ended successfully; verify result integrity separately |
| Index in completedIndexes | Controller has accounted successful completion of that index |
| Index in failedIndexes | Controller has exhausted the index or failed it under applicable policy |
| FailureTarget true | Job failure/termination process has begun; not necessarily fully drained |
| Complete or Failed condition | Terminal orchestration outcome after applicable termination handling |
| Validated expected manifest | Scientific publication eligibility under the specified policy |

Do not parse completedIndexes as a count of comma-separated entries: ranges can represent multiple indices. The [v1.36 Job API reference](https://v1-36.docs.kubernetes.io/docs/reference/kubernetes-api/batch/job-v1/) describes the indexed status fields and valid configuration combinations. Preserve a pinned interpretation and handle absent fields as unavailable rather than automatically as no failures.

For related operational context, the [GPU worker readiness gate qualification](/writing/kubernetes-gpu-worker-readiness-gate-qualification/) examines admission before a worker starts useful work; the [Slurm dependency failure acceptance guide](/writing/slurm-dependency-failure-acceptance/) looks at the independent problem of downstream execution after an upstream failure. Both support the same architecture principle: one control-plane observation cannot replace an output integrity check.

## Executed synthetic retry controls

This local model uses a three-index input and per-index retry budget of one. Events are supplied as ordered synthetic observations of identified attempts. A deliberately duplicated event for a failed attempt is ignored. In the first case the allowed number of failed indices is zero, so exhaustion of index zero leads to failure before the model processes the remaining events. In the second, one failed index is allowed to coexist with continued execution of the other two, but the final Job is predicted Failed. The third has a recovered index and all three successful logical indices.

The code executes only deterministic Python logic. It is not a test of the Kubernetes controller, its informer ordering, cleanup latency, concurrent Pods or deduplication implementation. Its simplified failure decision denotes the eventual terminal outcome in the case, not a claim of immediate Failed status at that event. Run under Python 3.12.16 and Linux 6.18.64, save as indexed.py.

```python
def reconcile(events, max_failed):
    accepted = set()
    failed = set()
    failures = {}
    seen = set()
    for index, attempt, success in events:
        key = (index, attempt)
        if key in seen:
            continue
        seen.add(key)
        if index in accepted or index in failed:
            continue
        if success:
            accepted.add(index)
        else:
            failures[index] = failures.get(index, 0) + 1
            if failures[index] > 1:
                failed.add(index)
        if len(failed) > max_failed:
            break
    job = ("Failed" if len(failed) > max_failed else
           "Failed" if len(accepted | failed) == 3 and failed else
           "Complete" if len(accepted) == 3 else "run")
    dataset = "admit" if accepted == {0, 1, 2} and job == "Complete" else "hold"
    print(f"max_failed={max_failed} success={sorted(accepted)} "
          f"failed={sorted(failed)} job={job} publish={dataset}")

events = [(0, 'a', False), (0, 'a', False), (0, 'b', False),
          (1, 'a', True), (2, 'a', True)]
reconcile(events, 0)
reconcile(events, 1)
reconcile([(0, 'a', False), (0, 'b', True),
           (1, 'a', True), (2, 'a', True)], 0)
```

```console
$ python indexed.py
max_failed=0 success=[] failed=[0] job=Failed publish=hold
max_failed=1 success=[1, 2] failed=[0] job=Failed publish=hold
max_failed=0 success=[0, 1, 2] failed=[] job=Complete publish=admit
```

Notice that the second run preserves successful indices 1 and 2. That behavior is useful in a scientific workflow where partial products can be examined, but the full ensemble still fails admission. A different workflow may explicitly authorize partial-result publication with a denominator, missing-index list and reason. Such a product should have a distinct label, never quietly enter the location or filename reserved for a complete ensemble.

## Proposed isolated cluster acceptance

Use a disposable v1.36 namespace and an authorized nonproduction cluster. Ask the administrator to establish bounded test resources and confirm server feature availability. Select an already approved, digest-pinned Python image available without an improvised registry pull or external account. Attach no credentials or volume containing research data. The following proposed manifest fragment is a minimal Job with a deterministic index-zero failure control, not a workload benchmark. Replace the image placeholder before applying and verify the API's server version and schema. Set a namespace quota appropriate to the test before launch. In this guide the manifest and kubectl operations were not executed.

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: indexed-acceptance
spec:
  completions: 3
  parallelism: 1
  completionMode: Indexed
  backoffLimitPerIndex: 1
  maxFailedIndexes: 1
  template:
    spec:
      restartPolicy: Never
      automountServiceAccountToken: false
      containers:
        - name: fixture
          image: REPLACE_WITH_APPROVED_DIGEST
          command:
            - python3
            - -c
            - |
              import os, sys
              i = int(os.environ["JOB_COMPLETION_INDEX"])
              print(f"index={i}", flush=True)
              sys.exit(1 if i == 0 else 0)
          resources:
            requests:
              cpu: 100m
              memory: 32Mi
            limits:
              cpu: 250m
              memory: 128Mi
```

Before applying, confirm the context and namespace. In the intended disposable namespace use server-side dry run; it is an API validation request, not a Pod launch. Do not reuse a namespace or Job name that might belong to another process. After review, create the Job using the captured manifest. Observe its status and Pods without scraping private cluster-wide state.

```sh
kubectl config current-context
kubectl -n indexed-qualification create --dry-run=server -f indexed.yaml
kubectl -n indexed-qualification create -f indexed.yaml
kubectl -n indexed-qualification get job indexed-acceptance -o yaml
kubectl -n indexed-qualification get pods -l batch.kubernetes.io/job-name=indexed-acceptance -o wide
```

Retrieve logs for individually identified fixture Pods and retain the UID, index, status and termination reason. Observe until the applicable terminal condition and Pod state settle. In the v1.36 documented policy, two failed Pods for index zero are expected in this simple uninterrupted execution, and the other indices should be accounted successful if they complete normally. Verify these observations rather than requiring a specific wall-clock order. Pod replacement races or infrastructure faults can change Pod counts and should be investigated independently.

Repeat in separate uniquely named Jobs with maxFailedIndexes set to zero and with all workers configured to succeed. The zero policy is expected to trigger termination after the first exhausted index; concurrently or previously completed indices are possible in a native system and should not be inferred from the synthetic event ordering. Test a deliberately corrupted application result with a nominally successful execution to prove the downstream gate detects data corruption even when the controller marks an index completed.

## Result gates, diagnosis and cleanup

Use a validator that compares the entire expected index set to validated immutable artifacts; it must reject unexpected indices, missing artifacts, duplicate selected attempts and results carrying a foreign Job UID. Inspect real scientific data checks appropriate to the application: shape, coordinate encoding, units, checksums, finite-value restrictions or conservation criteria. A checksum alone verifies bytes, not scientific meaning. Record the workload configuration and executable image digest next to those checks.

Measure elapsed time to index exhaustion separately from time to terminal Job status and time to accepted final manifest. Record both consumed resources and useful output, including failed attempts. A retry policy that hides frequent deterministic parameter failures can worsen throughput and tail completion; a threshold of zero can unnecessarily discard independent work if partial research products have genuine supported value. Make that choice against explicit error semantics and acceptance conditions, not just utilization objectives.

Rollback is bounded to test resources. Preserve the fixture manifests and logs, then delete each specifically enumerated test Job and its owned Pods using the approved process. Verify the associated test objects are gone; remove the dedicated staging dataset only if it is unambiguously fixture-owned. If a real rollout is contemplated, leave the prior result admission policy intact until the new validator passes both complete and partial-dataset controls. Roll back the controller and workload configuration through the documented management process rather than editing an active production Job or replacing its immutable workload template.

The useful procurement test is not whether a batch scheduler advertises retries. It is whether the system exposes authoritative index accounting, bounds unwanted work after failure, and lets the scientific owner distinguish a recoverable retry from an incomplete dataset without treating either as a reliable measurement of physical correctness.
