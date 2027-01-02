---
layout: post
title: "Accept Slurm workflow dependencies with an intentional failed array task"
seo_title: "Slurm Job Dependencies: aftercorr, afterok and Failure Recovery Tests"
description: "Stage a three-task workflow to test correlated array dependencies, whole-array completion, failure handling and safe recovery before scaling scientific pipelines."
summary: "Verify that failed upstream work cannot silently release downstream scientific processing or strand an entire pipeline."
date: "2027-01-01T07:58:00-05:00"
category: Scheduling
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/slurm-dependency-failure-acceptance/
tags: [Slurm, Scheduling, HPC, Job Arrays, Workflows, Reliability]
content_type: Technical guide
domain: Workload orchestration
---

A cluster can schedule thousands of GPU hours successfully while its research pipeline produces incomplete or stale data. One common contract error is choosing a dependency that permits a stage to start after an upstream failure, or assuming a successful rerun will automatically release every dependent job already waiting on the old attempt. A workload orchestrator should prove its dependency behavior against intentional failures before a large campaign.

This guide uses the SchedMD [sbatch dependency and failure options](https://slurm.schedmd.com/sbatch.html) and [job array dependency semantics](https://slurm.schedmd.com/job_array.html), checked January 1, 2027. Confirm the exact options using the installed Slurm version and local site documentation; this procedure was not run against a Slurm controller.

## 1. Choose the scheduling contract

Whole-array and correlated dependencies answer different questions. An analysis stage aggregating the final outputs of every upstream element should require whole-array success. Independent postprocessing of an array item can often progress while unrelated items are still running. Slurm exposes both options.

| Downstream requirement | Dependency | Testable expectation |
| --- | --- | --- |
| Any termination of all array elements | afterany | Audit or cleanup may run after mixed outcomes |
| Successful completion of all elements | afterok | Aggregate result stage must not run if one element failed |
| Success of the element with the same array index | aftercorr | Independent per-item stage may run for corresponding successful elements |
| At least one array element failed, after termination of all | afternotok | A failure workflow may trigger, without treating the failed data as valid |

These are scheduler conditions, not scientific validity guarantees. The task executable must return a nonzero exit status when it detects missing or corrupt output. Shell wrappers that end with a successful logging command can accidentally hide an earlier error. Do not let job completion substitute for a content manifest or domain-specific numerical validation.

## 2. Submit a bounded staging DAG

Use a disposable account and approved low-impact CPU partition, no real research input, no production cluster. The upstream payload fails item 1 deliberately while items 0 and 2 exit successfully. The command names below assume Slurm's documented `--parsable`, `--hold` and `--kill-on-invalid-dep` options; confirm these before submitting. A held upstream lets us submit dependencies while the antecedent is active, avoiding the job-record expiry window.

Run from an isolated shared directory. Set `STAGE_PARTITION` to the approved staging partition. Use a separate output directory per test attempt; this script is a prospective fixture.

```bash
set -euo pipefail
: "${STAGE_PARTITION:?set approved disposable partition}"
args=(-p "$STAGE_PARTITION" -N 1 -n 1 -c 1 --mem=128M --time=00:02:00)
submit_id() {
    local response id
    response=$(sbatch --parsable "${args[@]}" "$@") || return
    id=${response%%;*}
    [[ $id =~ ^[0-9]+$ ]] || return 1
    printf '%s\n' "$id"
}
parent=$(submit_id --array=0-2%2 --hold \
    --wrap='test "$SLURM_ARRAY_TASK_ID" -ne 1')
printf 'parent=%s\n' "$parent"
corr=$(submit_id --array=0-2%2 --kill-on-invalid-dep=yes \
    --dependency="aftercorr:$parent" --wrap='echo corresponding-task')
printf 'correlated=%s\n' "$corr"
join=$(submit_id --kill-on-invalid-dep=yes \
    --dependency="afterok:$parent" --wrap='echo success-only-join')
printf 'join=%s\n' "$join"
audit=$(submit_id --dependency="afterany:$parent" --wrap='echo terminal-audit')
printf 'audit=%s\n' "$audit"
scontrol release "$parent"
```

This is eight bounded task executions at most (three upstream, three correlated, one join, one audit), with expected non-execution of two dependent tasks. Save each assigned ID. If partial submission fails, leave the parent held and cancel only the test IDs already assigned to your disposable workflow. Avoid submitting repeatedly: wait for terminal state using the site's approved accounting and monitoring cadence.

## 3. Examine outcomes rather than the submission status

The return code from sbatch indicates whether submission succeeded, not the eventual result. Record queue reasons during the test and accounting after the cluster's normal delay:

```bash
squeue -j "$parent,$corr,$join,$audit" -o "%.20i %.12T %.40R"
sacct -j "$parent,$corr,$join,$audit" -X \
  --format=JobID,State,ExitCode,Start,End -P
```

The upstream array's middle task must fail; the correlated middle task and success-only join must not execute. With the explicit invalid-dependency kill option, invalid dependents should transition to cancellation rather than remain permanently pending. The successful correlated elements and afterany audit should run subject to ordinary placement and admission. Verify task output, start times, per-index states and the absence of unwanted side effects. Other failures such as insufficient resources, accounting lag or a site-specific policy must not be mistaken for correct dependency rejection.

SchedMD documents that a dependency that failed due to an antecedent's termination cannot be assumed to become valid if that antecedent is later requeued. Prefer a new, uniquely identified recovery attempt and rebuild its dependent edges. Reuse only independently verified artifact generations. Run an all-success negative-failure control by making the upstream script return zero for all three tasks and confirm every intended successful stage runs.

## 4. Adopt or roll back the DAG

Publish the tested dependency graph alongside a manifest of expected array indices, artifact identifiers and accepted validation results. A postprocessing task that reads "latest" from a reused output folder invalidates the test. Remove staged files and cancel remaining test IDs after recording evidence. Rollback is the previous tested workflow definition and its isolated output namespace; never release a job with failed dependencies by simply stripping the dependency field. This complements [array metadata concurrency](/writing/slurm-job-arrays-metadata-concurrency/) and [checkpoint and requeue contracts](/writing/slurm-checkpoint-signals-requeue-contract/).

Complement the failure-path tests with the offline [workflow critical path and deadline audit](/guides/workflow-critical-path-audit/), which evaluates declared duration dependencies without assuming that scheduler capacity is available.
