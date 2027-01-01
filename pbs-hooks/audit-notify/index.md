---
layout: resource
title: "PBS: Accounting, audit and notifications"
seo_title: "PBS accounting, audit and notifications: 9 scripts"
description: "Hooks that write audit records for submissions, changes and job ends, and notify admins about problems. 9 PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/audit-notify/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that write audit records for submissions, changes and job ends, and notify admins about problems."
no_contact: true
---
9 scripts. Each page has the full source, its settings and install steps.

## PBS queuejob hook

- [Log every PBS job submission as a JSON line](/pbs-hooks/log-submissions-as-json/) The accounting log records jobs once they are queued, in a format that needs a parser, and says nothing about rejected submissions that came before.

## PBS modifyjob hook

- [Audit every qalter change to PBS jobs](/pbs-hooks/audit-qalter-changes/) When a job's limits or account change after submission, the accounting log tells you that an alter happened but not clearly who asked for what.

## PBS management hook

- [Audit qmgr configuration changes on the PBS server](/pbs-hooks/audit-qmgr-changes/) A queue limit changes and nobody remembers who did it or what it was before.

## PBS modifyvnode hook

- [Log PBS node state transitions](/pbs-hooks/log-node-state-changes/) pbsnodes shows what state a node is in now, not when it went down or how often it flaps.

## PBS jobobit hook

- [Write a JSON record when each PBS job ends](/pbs-hooks/write-job-end-record/) The accounting E record holds everything about a finished job but in a key=value format with its own quoting rules.
- [Mail admins when PBS jobs end with system-level errors](/pbs-hooks/mail-admin-on-abnormal-job-exit/) Negative exit statuses mean PBS itself could not start or finish the job: a failed prologue, a stage-in error, a MoM that went away.

## PBS runjob hook

- [Log how long each PBS job waited before it ran](/pbs-hooks/log-queue-wait-at-run/) Wait time is the number users care about most and the one the scheduler does not report directly.

## PBS periodic hook

- [Report PBS jobs that have been queued for too long](/pbs-hooks/report-stuck-queued-jobs/) Jobs that can never run, because of an impossible request or a limit nobody will lift, sit in the queue for months.
- [Send a daily digest of PBS nodes that stay down](/pbs-hooks/report-long-down-nodes/) Nodes go offline for a quick fix and are forgotten, and capacity quietly shrinks.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
