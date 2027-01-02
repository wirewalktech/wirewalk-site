---
layout: post
title: "Require completed NCCL collectives before committing a distributed training step"
seo_title: "NCCL 2.28.9 Async Errors: Stream Completion and Recovery Acceptance"
description: "Qualify NCCL nonblocking communicators, asynchronous errors, CUDA stream completion and coordinated abort using an explicit training-step correctness gate."
summary: "An acceptance plan separates collective enqueue, GPU completion, numeric validation and safe restart after a failed NCCL communicator."
date: "2027-01-01T10:23:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/nccl-async-completion-recovery-acceptance/
tags: [NCCL, GPU, CUDA, AI infrastructure, Collectives, Reliability, Acceptance testing]
content_type: Technical guide
domain: High-speed networking
---

A distributed training job can enqueue a collective successfully on the host but never receive a valid reduction result on the GPU. Treating the enqueue timestamp as the end of the operation can lead to misleading benchmark tails or promotion of incomplete training state.

The useful acceptance metric is not just aggregate bus bandwidth. It is completion of the intended work, under the declared failure policy, without accepting a partial optimizer update.

**Evidence and scope:** NVIDIA NCCL 2.28.9 archived API and usage guides checked January 1, 2027. This is an integration acceptance procedure, not an executed GPU or NCCL test. A deterministic local Python model checks the evidence gate only. A framework may own communicator lifecycle internally; do not inject raw NCCL API calls into a framework-managed communicator.

## Separate enqueue, completion and application commit

NCCL's documented state has an important distinction: success from a stream-based submission can mean the operation was placed on the stream; an asynchronous failure may still emerge. With a nonblocking communicator, `ncclInProgress` means a call is still being issued or progressing in the background. Before issuing more NCCL work or CUDA kernels on the involved stream(s), wait for the relevant communicator state to become ready as documented.

| Phase | Required evidence |
| --- | --- |
| Initialization | Each intended rank has its own correct device and a ready communicator |
| Submission | Host return status and communicator-progress state, including group end if used |
| GPU execution | Completion from the intended stream and absence of reported communicator failure |
| Numerical validation | Expected values or workload-specific comparison of the complete result |
| Application promotion | All ranks agree on a single accepted generation of state |

A phase transition must not reuse an earlier generation's success marker. Record logical step ID and communicator generation together; a late status from the previous communicator cannot authorize a new step.

## Instrument the owned application or a small standalone canary

Before a test, record the CUDA and NCCL build, actual loaded NCCL library version using the documented `ncclGetVersion` API, exact GPU UUID and PCI mapping, rank topology, network plugin and framework/launcher versions. Pin the same clock, placement and message size across the fault-free baseline and failure test. Do not change adaptive routing, congestion control or power limits simply to make a timeout disappear.

The following is API-oriented integration logic rather than a complete training program. It assumes an owned communicator, one submitting thread per rank for this canary, and an independent control mechanism for coordinating failures. Every API result is checked; the watchdog deadline applies to initialization, submission progress, stream waiting and finalization.

```text
initialize a nonblocking communicator through ncclCommInitRankConfig
poll ncclCommGetAsyncError if the operation is still in progress
when every participating rank is ready, start generation G / step S
submit the deterministic reduction on the intended CUDA stream
if submission or group end is in progress, poll until ready or failed
then:
    poll ncclCommGetAsyncError for asynchronous communication failure
    query cudaStreamQuery for completion or a CUDA runtime error
    repeat with a bounded monotonic-clock deadline if not complete
on complete stream and healthy communicator:
    validate all elements, then collect rank-specific results
on error or expired deadline:
    stop new work and notify participating ranks via independent control
    reject generation G / step S and coordinate communicator teardown
```

Use the NCCL 2.28.9 error table to distinguish progress from failure and invalid inputs. A query return code and the asynchronous state written through its output argument are different checks. For a nonblocking grouped call, a return from the final group call also may precede issuance of the kernels. The stream must be the stream that actually carries the collective; successful completion on an unrelated stream is irrelevant.

For the minimum canary, use one rank per assigned GPU, with perhaps four ranks on a dedicated small allocation; each rank initializes a fixed 256-element integer vector with the rank's ID plus one. For the four-rank sum every element must equal ten, with no wraparound. Compare every element on each participating rank; do not substitute the average sum or one rank's result. Repeat through several generation IDs and record submission versus completion time separately. Real floating-point reductions need result-scale tolerances and an independently accepted reference, as different reduction sequences may have different rounding behavior.

## An offline acceptance model

The following original Python function models the required per-rank evidence. It deliberately treats missing evidence as a hold. This validates the policy, not the NCCL library or the truth of a submitted record.

```python
def accept(rows, ranks, generation, step):
    if len(rows) != len(ranks) or {r["rank"] for r in rows} != ranks:
        return False
    return all(
        r["generation"] == generation
        and r["step"] == step
        and r["submission"] == "ready"
        and r["async_state"] == "ok"
        and r["stream"] == "complete"
        and r["validated"] is True
        for r in rows
    )

base = dict(generation=7, step=12, submission="ready",
            async_state="ok", stream="complete", validated=True)
rows = [dict(base, rank=r) for r in range(4)]
assert accept(rows, set(range(4)), 7, 12)
assert not accept(rows[:-1], set(range(4)), 7, 12)
for key, bad in [("generation", 6), ("submission", "in_progress"),
                 ("async_state", "error"), ("stream", "pending"),
                 ("validated", False)]:
    modified = [dict(rows[0], **{key: bad})] + rows[1:]
    assert not accept(modified, set(range(4)), 7, 12)
print("PASS: complete record plus six rejection cases")
```

The code was run on local CPU-only Python:

```text
PASS: complete record plus six rejection cases
```

## Require a bounded failure and restart contract

Use a disposable harness and pre-approved isolated allocation for failure injection, with a scheduler-enforced cleanup bound. First reproduce the complete no-fault case. Then withhold a participant at a test-controlled point or inject a documented failure in an owned harness; never disconnect live fabric infrastructure or alter a production job. Independently verify the test harness's actual injection before interpreting the failure.

On a fatal communicator error, the reviewed NCCL documentation calls for coordinated abort and creation of a replacement communicator. Its fault-tolerance guidance requires nonblocking communicators for safe abort and that no thread be executing NCCL operations while abort is invoked. The active surviving participants must coordinate invoking the abort on their communicator. Use a separate control path or external supervisor that is itself time-bounded; coordinating abort using the failed collective would recreate the problem. Do not assume abort returns immediately; an external launch/scheduler cleanup limit is essential.

Neither a timeout nor a partially completed collective gives a trustworthy result. If recovery in place is unsupported, restart the job from an independently checked committed checkpoint. NCCL 2.28.9 also documents communicator shrinking; that operation does not reconstruct gradients or optimizer state or prove that a framework supports the new membership. Require a separate integration test before allowing elastic membership.

Accept the failure path only if no incomplete step is published, the incident reaches the intended control path inside the agreed time bounds, resources are released, and a new well-identified communicator and application state produce the expected next accepted result. Preserve logs of error classes, generation/rank mapping, device and fabric evidence, and the final scheduler allocation state. If the case hangs or a result passes prematurely, reject the release and return to the known-good application/communication build; do not treat a larger timeout as the fix.

## References and related engineering

- [NVIDIA NCCL 2.28.9 communicator creation, error handling and fault tolerance](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2289/user-guide/docs/usage/communicators.html).
- [NVIDIA NCCL 2.28.9 communicator API and async progress](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2289/user-guide/docs/api/comms.html).
- [NCCL collective bandwidth interpretation](/writing/nccl-tests-collective-bandwidth/).
- [Physical rail identity for NCCL](/writing/nccl-physical-rail-identity-audit/).
- [Distributed AI checkpoint restart testing](/writing/distributed-ai-checkpoint-storage-restart-testing/).
- [Infrastructure guides](/infrastructure/).

Related engineering method: [Qualify launch ordering across multiple NCCL communicators](/writing/nccl-multiple-communicator-launch-order-qualification/).
