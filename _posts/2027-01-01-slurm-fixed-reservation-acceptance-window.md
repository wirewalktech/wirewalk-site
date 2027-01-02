---
layout: post
title: "Qualify the Slurm reservation window before accepting a fixed-node benchmark"
seo_title: "Slurm Reservations: Fixed-Node Benchmark Admission and Time Boundaries"
description: "Audit reservation flags, account and user access, expanded host identities, fixed window boundaries and independent readiness before staging HPC acceptance tests."
summary: "A small executed policy oracle rejects late, misplaced, unauthorized, unready and flexible benchmark plans without pretending to run a scheduler."
date: "2027-01-01T22:36:16-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/slurm-fixed-reservation-acceptance-window/
tags: [HPC, Slurm, Scheduling, Reservations, Procurement, Acceptance, Benchmarking]
content_type: Technical guide
domain: HPC scheduling and resource management
reference_topics: [schedulers, reliability, benchmarking, architecture-procurement]
---

Slurm advanced reservations can be useful when an acceptance test depends on access to a particular node cohort during an agreed interval. A procurement test that requires an identified server, accelerator topology or fabric path cannot necessarily accept a different node purely because its model number matches. A test that begins before the approved interval or ends afterward can also perturb the next scheduled activity. A reservation name is not by itself a verified contract for any of these operational boundaries.

The relevant baseline here is Slurm 24.11.5 as documented in the Debian trixie [scontrol manual](https://manpages.debian.org/trixie/slurm-client/scontrol.1.en.html) [sbatch manual](https://manpages.debian.org/trixie/slurm-client/sbatch.1.en.html) and [squeue manual](https://manpages.debian.org/trixie/slurm-client/squeue.1.en.html). Check installed versions on the intended cluster before using flags; site association, scheduling, accounting, node features and enforcement configuration are part of the deployment contract. An independent Python fixture below executes simplified policy checks against fictional nodes, users and times. No reservation has been created, queried or exercised on a Slurm cluster by Wirewalk for this article.

## Make the reservation semantics an input to the test

A reservation can be created for a set of specific node names, a required number of nodes or other resources according to the local release's supported options. The scontrol manual describes a number of options that can materially change what an approved window means. Read what is actually configured and returned by the controller rather than relying on a request ticket.

For a fixed-node test, prefer a separately reviewed explicit set of nodes when that configuration supports the intended test. SPEC_NODES is an output flag indicating specified nodes; it is not an instruction to set that flag on the command line. STATIC_ALLOC is a documented way to avoid automatic changes to a selected node set. The REPLACE and REPLACE_DOWN behavior described in the manual can replace unavailable members in suitable count-based reservations; default replacement behavior is also documented. An architect benchmarking a specific machine therefore has to compare actual expanded node identity at observation and at launch. Automatically replacing a bad node may be useful for delivering general compute capacity, but conflicts with some hardware acceptance obligations.

Time and targeting semantics need the same scrutiny. FLEX permits a job requesting a reservation to use resources outside the reservation and run outside its time bounds. MAGNETIC can cause jobs to be considered for the reservation even when not explicitly requested. TIME_FLOAT moves the start time as current time advances. OVERLAP permits overlapping reserved resources; IGNORE_JOBS can ignore running jobs during reservation creation. MAINT also has specific overlapping-resource and accounting semantics. For this narrow test policy, these flags require review, not a conclusion that the named reservation hews to a fixed interval and fixed exclusive cohort.

The schedule must also account for the default handling of pending jobs after a reservation ends and the NO_HOLD_JOBS_AFTER flag. An approved test should define what happens to its own outstanding submissions before the window expires, rather than relying on a reservation's disappearance to stop the workflow. A reservation change or a timed-out test is not a reason to cancel another researcher's job.

| Required gate | Evidence before benchmark execution |
| --- | --- |
| Name and scope | Reservation response, cluster identity, flag list and exact approved version |
| Fixed members | Resolved hostnames; separately verified accelerators, fabric ports and topology |
| Approved interval | Controller's actual start and end, reconciled timezone, and job walltime including teardown |
| Submitter authorization | Test's effective user and association/account, plus reservation access restrictions |
| Available state | Real allocation, node readiness, no incompatible co-tenancy or other maintenance affecting the plan |
| Release | Actual final test state, measured elapsed time and scheduler cleanup before handoff |

User and account constraints can both apply. The manual specifies that when both Users or Groups and Accounts are present, a job must satisfy both. Account ancestry and denylists have meaning in the real controller; root and the configured SlurmUser receive special access. Do not infer test-user eligibility from what a privileged administrator can do. The simple policy fixture assumes explicit positive user and account lists with no descendants, groups, exceptions, alternate associations or administrator override.

## Validate a deliberately stricter local admission contract

This fixture treats the reservation as a fixed-node, closed-policy window. It does not implement Slurm's scheduler, priority, backfill, association hierarchy, replacement flags, recurring reservations or the hostlist grammar. Inputs are already expanded, timestamps are explicitly UTC, and a planned running interval must fit before the recorded end. A passing result says the proposed plan fits the synthetic checks; it does not predict actual job allocation, start time, exclusivity or hardware readiness. Readiness is an externally provided boolean set in this small model.

Save as reservation_gate.py:

```python
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
@dataclass(frozen=True)
class Reservation:
    start: datetime
    end: datetime
    hosts: frozenset[str]
    users: frozenset[str]
    accounts: frozenset[str]
    flags: frozenset[str]
@dataclass(frozen=True)
class Plan:
    start: datetime
    minutes: int
    hosts: frozenset[str]
    user: str
    account: str
# Local admission policy is intentionally narrower than Slurm.
# Refuse flags other than known fixed-node metadata and static allocation.
def eligible(r, p, ready):
    if r.flags - {"STATIC_ALLOC", "SPEC_NODES"}:
        return "flags"
    if r.end <= r.start or p.minutes <= 0 or not p.hosts:
        return "invalid"
    if not r.start <= p.start < p.start + timedelta(minutes=p.minutes) <= r.end:
        return "time"
    if p.user not in r.users or p.account not in r.accounts:
        return "identity"
    if not p.hosts <= r.hosts:
        return "hosts"
    if not p.hosts <= ready:
        return "readiness"
    return "pass-oriented-policy"
t = datetime(2027, 1, 2, 16, tzinfo=timezone.utc)
r = Reservation(t, t + timedelta(hours=2), frozenset({"gpu-a","gpu-b"}),
                frozenset({"fixture-user"}), frozenset({"fixture-project"}),
                frozenset({"SPEC_NODES", "STATIC_ALLOC"}))
p = Plan(t + timedelta(minutes=15), 90, r.hosts, "fixture-user", "fixture-project")
cases = [
    ("inside", r, p, r.hosts, "pass-oriented-policy"),
    ("late", r, replace(p, minutes=110), r.hosts, "time"),
    ("outside", r, replace(p, hosts=frozenset({"gpu-c"})), r.hosts, "hosts"),
    ("wrong account", r, replace(p, account="other"), r.hosts, "identity"),
    ("unready member", r, p, frozenset({"gpu-a"}), "readiness"),
    ("flexible policy", replace(r, flags=r.flags | {"FLEX"}), p, r.hosts, "flags"),
]
for label, res, plan, ready, want in cases:
    got = eligible(res, plan, ready)
    assert got == want
    print(f"{label}: {got}")
```

Actual local execution January 1, 2027:

```console
$ python --version; python reservation_gate.py
Python 3.12.16
inside: pass-oriented-policy
late: time
outside: hosts
wrong account: identity
unready member: readiness
flexible policy: flags
```

The inside case schedules a ninety-minute hypothetical run fifteen minutes into a two-hour window and leaves time for cleanup. The late case extends beyond that window. Host member gpu-c is outside the agreed set; the wrong-account case passes the user check but fails the account constraint. The unready member fails despite belonging to the reservation. The final case rejects FLEX because the narrow policy refuses anything permitting work beyond the designated boundary. The intended result is conservative hold, not a claim the real scheduler would reject a FLEX request.

## Observe an actual lab reservation without creating or mutating it

The following commands are a proposed procedure to execute only in a site-approved staging environment with an existing reservation; they have not been run against a production controller. Capture the cluster context and the effective submitter identity first. In environments with federated clusters or multiple slurm.conf files, confirm the configured controller before any operation. Direct output to a private evidence directory, since controller output may contain sensitive accounts or hostnames.

```sh
scontrol --version
date -Is
scontrol -o show reservation "$RESERVATION"
scontrol -o show node "$APPROVED_NODELIST"
squeue --reservation="$RESERVATION"
scontrol show hostnames "$APPROVED_NODELIST"
```

Here RESERVATION and APPROVED_NODELIST are previously reviewed values from the test plan, not values to guess. Capture the effective node set from the reservation as well, and expand that hostlist separately through the documented hostlist utility or controller. Do not parse node ranges by splitting on commas: expressions such as a bracketed sequence of indices are not simple comma-delimited hostnames. Compare sets of exact identifiers, retain duplicates or malformed lines as errors, and compare node attributes separately. Verify that the account and user restriction is the one inherited by the actual test job; confirm associated account ancestry and policy through authorized site procedures. Site commands may expose only the reservations and accounting data that the current identity may access.

Controller time output may not include a numeric UTC offset. Determine the authoritative timezone and convert both displayed bounds and actual job timestamps, retain the originals, and reject ambiguous conversions around daylight-saving transitions. The model's aware UTC datetimes avoid that issue, but do not parse a real cluster's time strings. Reserve explicit margin for scheduler startup, application cleanup and release instead of setting job walltime to the entire reservation duration. Observe current readiness from the scheduler and the site’s independent commissioning record; a node being included and being usable are different conditions.

For a controlled end-to-end test, the approved submitter might submit one small payload with explicitly requested reservation, host identities, account and short time limit, only after confirming the site's reservation and permission boundaries:

```sh
sbatch --reservation="$RESERVATION" --nodelist="$APPROVED_NODELIST" \
  --account="$APPROVED_ACCOUNT" --nodes=2 --ntasks-per-node=1 \
  --time=00:05:00 --wrap='hostname'
```

The two-node example assumes exactly two approved nodes and a compatible partition. It is not a general-purpose command for an arbitrary hostlist; adapt the count to the approved cohort, retain the returned job ID, and review site policies before execution. Note that the job's nodelist option and node count must agree with the intended allocation and do not by themselves establish exclusivity. Inspect the job with scontrol and its actual allocated hosts before running the benchmark, then compare output against the contract. For a per-rank topology probe use a verified launcher rather than treating the batch shell’s single hostname as evidence for both hosts.

If the job remains pending, capture the reason and actual reservation state rather than submitting a succession of duplicates. If it starts with an unexpected member or account, stop that specific test using the approved local rollback procedure, record the evidence, and do not change reservation flags or cancel another user's work. A site operator may choose to recreate an incorrect staging reservation after confirming unrelated allocations and maintenance; this is deliberately not prescribed as a blanket change.

Acceptance is a combination of observed allocation identity, verified workload correctness, start/end boundary, applicable co-tenancy isolation and safely completed teardown. A synthetic policy pass is useful for screening test plans before queue submission, but actual reservation admission depends on the scheduler and cluster policy and remains independently verified at execution.

Continue with [maintenance queue-impact planning](/writing/slurm-what-if-drain-maintenance-queue-impact/), [Slurm pending causal-chain analysis](/writing/slurm-pending-job-causal-chain-explain/), and [job-step resource isolation](/writing/slurm-exact-overlap-job-step-admission/).
