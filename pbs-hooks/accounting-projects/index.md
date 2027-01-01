---
layout: resource
title: "PBS: Accounts and projects"
seo_title: "PBS accounts and projects: 7 scripts"
description: "Hooks that require, validate and lock the account or project a job is charged to, and check allocation balances."
permalink: /pbs-hooks/accounting-projects/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that require, validate and lock the account or project a job is charged to, and check allocation balances."
no_contact: true
---
7 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Require an account string on every PBS job](/pbs-hooks/require-account-string/) Usage that is not tagged with an account cannot be billed or reported.
- [Check PBS account strings against a membership file](/pbs-hooks/validate-account-from-file/) A format check does not stop users charging work to someone else's account.
- [Require a project on every PBS job](/pbs-hooks/require-project/) PBS assigns a placeholder project when the user gives none, so fairshare and reports lump that work together.
- [Reject PBS jobs that exceed the project's allocation](/pbs-hooks/check-allocation-balance/) Without a balance check, a project can queue far more work than it has hours for and only find out at the end of the quarter.

## PBS runjob hook

- [Hold PBS jobs at run time when the allocation is spent](/pbs-hooks/hold-job-when-allocation-exhausted/) A balance check at submission is stale by the time a job reaches the front of the queue.

## PBS jobobit hook

- [Deduct used core-hours from a ledger when PBS jobs end](/pbs-hooks/update-allocation-ledger/) Balance checks are only as good as the balance they read.

## PBS modifyjob hook

- [Lock the PBS account and project after submission](/pbs-hooks/lock-account-after-submission/) Checks on the account at submission mean little if qalter -A can swap it afterwards.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
