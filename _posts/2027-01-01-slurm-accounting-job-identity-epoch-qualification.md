---
layout: post
title: "Qualify Slurm job-accounting identities before joining benchmark results"
seo_title: "Slurm sacct Duplicate Job IDs: Accounting Identity and Epoch Validation"
description: "Reconcile cluster, accounting row identity, submit and completion timestamps, duplicate records and exact workload generations before accepting HPC benchmark results."
summary: "A small executed accounting identity oracle shows how identical numeric job IDs can refer to distinct allocations, and rejects conflicting status readbacks."
date: "2027-01-01T23:31:36-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/slurm-accounting-job-identity-epoch-qualification/
tags: [HPC, Slurm, Accounting, Benchmarking, Scheduling, Reliability, Acceptance]
content_type: Technical guide
domain: HPC scheduling and resource management
reference_topics: [schedulers, observability, reliability, benchmarking, architecture-procurement]
---

A run acceptance pipeline often joins application output to Slurm accounting to establish the time, node cohort and execution state. Joining the result manifest solely on numeric job ID can silently associate it with the wrong allocation. Job numbering can be reset, independent clusters can use the same number, requeues can alter the job's recorded submit time, and different job-step records do not always describe the same unit of work. If a faster failed candidate is credited with a previously completed job's accounting state, procurement can be decided on incorrect data.

The baseline is Slurm 24.11.5 packaged in Debian trixie's [sacct manual](https://manpages.debian.org/trixie/slurm-client/sacct.1.en.html) and [scontrol manual](https://manpages.debian.org/trixie/slurm-client/scontrol.1.en.html). These version-specific upstream-derived manuals document the duplicate-record selection policy and relevant fields. Other accounting releases and data retention configurations can expose different fields; validate the exact installed version and slurmdbd/site accounting policy. The Python fixture below is an executed independent model of synthetic accounting records, not a query of a Slurm controller or an implementation of Slurm's database.

## Separate submission identity, accounting record and science result

At submission, assign an application generation identifier that does not depend on numeric job identity. Capture cluster name, authorized project, workload/configuration digest, expected input generation and planned acceptance boundary from the orchestration workflow. Store the actual job identifier returned by the scheduler in the same private record, along with the observed timestamp and relevant identity of the submitter. On completion, capture the actual application result status and accepted result digest. This evidence allows a recovered collector to reconcile accounting rather than pretending that a job name or filename uniquely identifies scientific output.

Slurm's sacct duplicate option is designed to include records that otherwise may be hidden when the job number is reused. The documented ordinary selection for a job ID returns the most recent job with that number in the specified selection; duplicate selection can return multiple matching records and revoked federated sibling jobs that would otherwise be hidden. The manual also describes original submit-time discovery after a requeue using duplicate selection. A query with duplicate records enabled does not by itself identify which one belongs to the current approved run. Time window, cluster identity, relevant association and the independent submission ledger are part of that decision.

The DBIndex field names a unique database index for entries in the job table. In the local oracle below, cluster plus DBIndex identifies a synthetic allocation row within a known accounting observation context. Do not use DBIndex alone as a globally durable key across database restores, multiple databases or independent clusters. JobIDRaw and JobID are useful fields and not substitutes for the accounting authority and run generation. The reported identifier syntax can differ among array and heterogeneous job components, and steps must not be confused with the top-level allocation. Code should parse these intentionally rather than strip punctuation and combine unrelated child rows. In systems with an accounting database migration or restored snapshot, retain the accounting epoch in your collector metadata and requalify the join.

| Identifier or field | Evidence role |
| --- | --- |
| Application run UUID and manifest digest | Unique intended scientific result in orchestration ledger |
| Cluster/accounting authority and observation epoch | Defines namespace in which accounting records are interpreted |
| JobID and JobIDRaw | Scheduler-reported identifiers; preserve component/step syntax |
| DBIndex | Job-table entry identity in that accounting context |
| Submit, Start and End | Reconcile window and lifecycle with independent run ledger |
| State and ExitCode | Execution evidence at its reported boundary, not proof of scientific correctness |
| Result digest and verification | Confirms the exact accepted output after the job |

The acceptance collector must remain conservative about missing or ambiguous records. Accounting can arrive after an application finishes, and local policy can prevent access, suppress records or purge them. A missing result in one polling interval is not a successful run or proof a job never existed. Retry with a finite elapsed deadline and the same explicit query context. Report unobserved status distinctly from job failure and never convert an empty or truncated output into a completion flag.

## Validate a synthetic row join

This fixture uses three fictional allocation rows sharing the same numeric identifier: two generations in one cluster, one in another cluster. Two of them share the same fabricated index under different cluster namespaces. An identical repeated observation is idempotent in this simplified ledger. An inconsistent observation with the same record identity is a conflict to reconcile, not silently overwrite. The policy models only final allocation records in a frozen readback; real job states can legitimately evolve, and a real collector must use observations, source freshness and lifecycle rules to distinguish evolution from inconsistencies. It does not model federation, arrays, requeues, job steps or actual DBIndex allocation.

Save as sacct_identity.py:

```python
from dataclasses import dataclass, replace
@dataclass(frozen=True)
class Row:
    cluster: str
    idx: int
    raw: str
    submit: str
    state: str
    end: str
rows = [
    Row("east",100,"317","2026-10-10T14:00:00","COMPLETED","2026-10-10T14:05:00"),
    Row("east",600,"317","2027-01-01T18:00:00","FAILED","2027-01-01T18:05:00"),
    Row("west",100,"317","2027-01-01T18:00:00","COMPLETED","2027-01-01T18:10:00"),
]
def index(rs):
    result = {}
    for r in rs:
        k = (r.cluster,r.idx)
        if k in result and result[k] != r:
            raise ValueError("conflicting record versions require reconciliation")
        result[k] = r
    return result
ledger = index(rows + [rows[0]])
assert len(ledger) == 3
print("numeric job ids:",len({r.raw for r in rows}),"distinct allocation rows:",len(ledger))
approved = ("east",600)
r = ledger[approved]
assert r.state == "FAILED"
print("approved east generation:",r.submit,r.state)
print("other cluster generation:",ledger[("west",100)].state)
try:
    index(rows + [replace(rows[1],state="COMPLETED")])
except ValueError:
    print("conflicting readbacks: held for reconciliation")
else:
    raise AssertionError("conflict escaped")
assert sum(r.state=="COMPLETED" for r in ledger.values()) == 2
print("completed allocation rows: 2; approved result not accepted")
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python sacct_identity.py
numeric job ids: 1 distinct allocation rows: 3
approved east generation: 2027-01-01T18:00:00 FAILED
other cluster generation: COMPLETED
conflicting readbacks: held for reconciliation
completed allocation rows: 2; approved result not accepted
```

The numeric job-ID grouping would have hidden two records. The approved candidate generation is failed even though two other allocations report completed. Counting these other allocations as the candidate's success would be a false acceptance. The conflicting readback is intentionally rejected rather than assigning a final record state using last-write-wins. No Slurm server or accounting database was contacted by the executed fixture.

## Read staging allocations with explicit context

On an authorized Slurm staging environment with accounting enabled, begin by checking sacct version and supported format fields. Use your own visible allocation's exact ID from the private run ledger and an explicit expected UTC time window. These prospective read-only commands use placeholders from that ledger; they are not executed here. Do not set these variables to unknown or other users' identifiers:

```bash
sacct --version
sacct --helpformat
: "${CLUSTER:?set approved cluster}"
: "${JOB:?set approved job identifier}"
: "${SINCE:?set UTC window start}"
: "${UNTIL:?set UTC window end}"
TZ=UTC SLURM_TIME_FORMAT=standard sacct -M "$CLUSTER" -D -X -P -n \
  -S "$SINCE" -E "$UNTIL" -j "$JOB" \
  --format=Cluster,DBIndex,JobID,JobIDRaw,Submit,Start,End,State,ExitCode,ElapsedRaw
```

Check site timezone and accounting storage behavior; output without offsets cannot establish timezone by itself, so reconcile the chosen controller/client convention. A site might not allow the requested cluster selection or fields. Use the administrator's authorized scoped readback if the normal user cannot access them; never bypass access controls. The -X view selects allocation records without steps; it is useful for identity reconciliation, not step-level utilization statistics. Step-specific evidence must be fetched separately using the same cluster/window and relevant job and step identity, then tied to the approved parent. Do not use a count of allocation and step records as a count of independent benchmark runs. Validate the parsable delimiter, field order, complete values, any truncation, and error output before parsing. Do not log private user submission arguments, project secrets or actual paths.

In a disposable staging test, create two independently identified synthetic successful jobs and one job that deliberately returns a failed application result using the approved job test harness. Do not reset the job counter or alter scheduler settings just to produce a duplicate-ID scenario; the offline fixture covers that case. If a requeue policy is part of the supported workflow, use a separately approved staging case and record each attempt's generation and result provenance. Compare the scheduler-reported state and exit code against the known test outcomes, while validating result bytes separately. A requeued workflow may contain repeated attempts but only an identified verified result is admissible.

## Require an unambiguous accounting join

Measure accepted runs using the scientific result ledger, with one selected and reconciled accounting identity per relevant attempt. Preserve failed, cancelled, incomplete and unresolved attempts as separate categories. A date-limited query that hides original records does not prove there were no other attempts. Collect the expected observation timestamps, record context and data source for any unresolved joins and withhold them from efficiency or comparative performance denominators until reconciled. A dashboard should display ambiguous identity as a failure of evidence rather than a negative or positive result. Resolve uncertainty with the authorized accounting owner; do not fabricate a row.

If a candidate collector assigns a result to the wrong cluster, record or epoch, freeze its acceptance output, withdraw the candidate collector and restore the last approved read-only query and join policy. Preserve previously approved decisions and investigate whether any depended on ambiguous IDs. This is data-analysis rollback, not an instruction to reset Slurm accounting or resubmit jobs. A verified result count and reconciled attempts give the architects a defensible throughput denominator; hardware purchase decisions should not turn on the shortest duration from an unrelated job.

Related guides: [Slurm efficiency accounting traps](/writing/slurm-efficiency-accounting-traps/), [Slurm checkpoint signals and requeue contract](/writing/slurm-checkpoint-signals-requeue-contract/), and [Slurm heterogeneous job component placement](/writing/slurm-heterogeneous-job-component-placement/).

Related engineering method: [Qualify Linux worker completion identity in HPC result collectors](/writing/hpc-worker-pidfd-completion-qualification/).
