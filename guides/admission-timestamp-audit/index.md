---
layout: resource
title: "HPC admission timestamp audit"
seo_title: "HPC Queue Audit: Measure Release-to-Acceptance, Not Just Slurm Wait"
description: "Audit fixed workload cohorts offline, separating pre-submission admission, eligibility, queue wait, execution and scientific acceptance while retaining rejected, pending and missing cases."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable scheduler evaluation tool
permalink: /guides/admission-timestamp-audit/
---

Queue tests that start the clock when a job enters Slurm can reward a policy that simply delays submission. A completed-job percentile can also look excellent when the slowest or rejected requests never enter the denominator. Use a fixed release cohort, a common observation cutoff and independent scientific acceptance to assess admission and scheduling together.

This tool follows the architecture question raised in [Wirewalk Signal's PakHPC-MARS research coverage](/signal/2026-12-28/#research-frontiers-pakhpc-mars-shows-why-gpu-admission-must-count-time-before-slurm-submission). It is an independent audit method, not a reproduction of those authors' scheduler, results or workload.

Download the [offline Python audit](/assets/lab-tools/admission-timestamp-audit.py) and [synthetic known-answer fixture](/assets/lab-tools/admission-timestamp-fixture.json) ([MIT license](/assets/lab-tools/LICENSE.txt)). Python 3 standard library only; no network, scheduler connection or modification of records. It supports one attempt per declared case per cohort; use a different event model for retries, preemptions, requeues, multiple allocations, clock skew or overlapping lifecycle stages.

## Set the admission clock before the pilot

Choose the same fixed scientific workload case IDs for each policy; release them under the same declared schedule and resource conditions, on a common clock (separate trial dates are outside this implementation unless the clocks are explicitly and consistently normalized before audit). Before any policy screening, capture a release receipt outside the scheduler. Record submission acknowledgement, first eligibility, first start, execution end and independent acceptance/rejection on one synchronized UTC timeline, in integer seconds. Output validation may follow execution. Hold all policies to the same cutoff and retain cases that never produced a job ID.

| Field | Meaning |
| --- | --- |
| cutoff | Common observation end; no evidence collected later enters this audit |
| required | Complete, unique set of case IDs for every policy |
| cohorts[].id | Policy or pilot label |
| records[].id | One member of the required set; one attempt per policy |
| release | Receipt at the external admission boundary |
| submit | Successful scheduler submission |
| eligible | Eligible to run under the scheduler policy |
| start | Actual start of allocation |
| end | Termination observed for the attempt |
| decision | Independently recorded acceptance or rejection |
| outcome | accepted, rejected, or pending |

Use null for clocks not reached; omit wholly unobserved records, which are counted as missing. Do not label lost logs as explicit rejection, or reject pending work merely to make the percentile look good. A recorded rejection may precede submission; a rejection after start must have an execution end. Pending cases have no final decision and can include finished jobs awaiting validation. The tool rejects different observed release times for the same case across cohorts, and missing intermediate clocks followed by later milestones; reconcile partial or contradictory logs before comparing. Identifiers must be anonymous case labels, not user names or job names; the schema accepts only short alphanumeric identifiers with hyphens/underscores.

## Read the measures

The audit reports the full cohort denominator and counts of accepted, rejected, pending and missing cases. Each interval has its own observed sample count and nearest-rank median, p95, and maximum, in seconds:

- release to submission (admission staging)
- submission to eligibility (policy/dependency hold)
- eligibility to start (eligible queue delay)
- start to end (execution wall time, not active GPU time)
- end to decision (result validation)
- release to decision for accepted cases only
- release to cutoff for pending cases (lower bound on eventual time to decision)

An interval gets a numeric value only when both endpoints exist. These observed-only distributions are **not estimates of the missing cases, censor-adjusted survival curves or end-to-end SLO pass rates**. Never sum stage p95 values to obtain an end-to-end p95. Missing timestamps have no defensible age, and the number of pending cases matters independently of how long they have waited.

## Run the synthetic known-answer check

Save both downloads in a local scratch directory:

```console
$ python3 admission-timestamp-audit.py admission-timestamp-fixture.json
```

The fixture was executed locally January 1, 2027 ET. It contains invented case times, not cluster measurements. Selected actual output fields:

| Policy | Accepted / required | Rejected | Pending | Missing | Accepted release-to-decision p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| full | 4 / 4 | 0 | 0 | 0 | 65 s |
| partial | 1 / 4 | 1 | 1 | 1 | 12 s |

The incomplete policy's 12-second percentile contains only one accepted result; it cannot be ranked against the full policy as a better end-to-end service. Its pending case has been open for 90 seconds at cutoff. Exit code 0 means all declared cohorts have every required case accepted; 1 means hold for incomplete acceptance; 2 means invalid or unreadable input. Eight local unit tests cover this known-answer comparison, absent records, invalid or unmatched release timestamp sequences, IDs and types, duplicate JSON keys, CLI hold status and 100 integer nearest-rank sample sizes. No production scheduler or real jobs were contacted.

## Reconcile against approved accounting data

The [SchedMD Slurm 26.11 sacct manual](https://slurm.schedmd.com/sacct.html) documents allocation/step accounting, Submit, Eligible, Start, End and selection by job ID; the default eligible-time filter can omit jobs that never became eligible. For an approved pilot only, first check the installed release's manual and supported fields; use the exact job IDs from the external receipt register. The following read-only command is a documented procedure, not an executed cluster command. Replace the two synthetic IDs before use:

```sh
sacct -X -n -P -j 12345,12346 \
  --format=JobIDRaw,Submit,Eligible,Start,End,State,ExitCode
```

Normalize Slurm timestamps using the documented site timezone and date rules; do not assume displayed local times are UTC. Account for arrays, federation and requeue separately before mapping IDs; verify accounting retention, source permissions, complete event recording and time synchronization. A missing or absent record must be reconciled with the external register, not discarded. A successful scheduler exit is not evidence of a scientifically valid result. Reconcile decisions with output checks (e.g., solver tolerances, conservation residuals, model accuracy or deterministic checks). Do not publish cluster logs or identifiable project records.

## Pilot decision gates

1. Capture one shared release schedule and independent acceptance criteria before looking at policy results. Include a challenging mix of memory sizes, job durations and dependency conditions.
2. Inspect coverage and acceptance before comparing timings. With unequal accepted cohorts, incomplete evidence or policy-specific cases, report hold rather than declaring a faster policy.
3. Diagnose whether the difference occurs before submission, while ineligible, in the eligible queue, in execution or in validation. Compare identical hardware, job resources, reservations, initial backlog and test conditions; record changes explicitly.
4. Repeat under agreed workloads and load bands. Report measured denominator, observation window and distribution uncertainty. For retry-inclusive or deadline-censored analysis extend the evidence model instead of smuggling extra attempts into this one.
5. Keep scheduling experiments isolated; this audit changes no cluster state and does not authorize admission policy or scheduler configuration changes.

Related: [ensemble deadline planning](/guides/ensemble-deadline-planner/), [benchmark evidence integrity](/guides/benchmark-evidence-integrity/), [HPC accepted-result tariff audit](/guides/accepted-result-tariff-audit/), [scheduler engineering collection](/library/themes/schedulers/).
