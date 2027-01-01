---
layout: resource
title: "LSF: Audit logging and notifications"
seo_title: "LSF audit logging and notifications: 6 scripts"
description: "epsub, eexec and post-exec scripts that record submissions and job ends and notify users or admins. 6 LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/audit-notify/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "epsub, eexec and post-exec scripts that record submissions and job ends and notify users or admins."
no_contact: true
---
6 scripts. Each page has the full source, its settings and install steps.

## LSF epsub

- [Log every LSF submission, accepted or failed, to syslog](/lsf-scripts/log-submissions-as-json/) lsb.events records jobs that were accepted, in a format that needs a parser, and nothing about submissions that failed.
- [Tell LSF users where their job actually went](/lsf-scripts/print-submission-summary/) When esubs route jobs and fill in defaults, what is queued is not what the user typed.

## LSF eexec

- [Log LSF job starts on the execution host with eexec](/lsf-scripts/audit-job-start-eexec/) Security teams ask which user ran what on a host at a given time, and want the answer from the host's own logs rather than from the scheduler.

## LSF pre-exec

- [Keep a copy of every LSF job script](/lsf-scripts/save-job-script-copy/) When a user asks why a job from last month behaved differently, the script they submitted has usually been edited since.

## LSF post-exec

- [Write a JSON record when each LSF job ends](/lsf-scripts/write-job-end-record/) lsb.acct holds everything about finished jobs in a positional format that needs a dedicated parser.
- [Mail LSF admins when jobs end with chosen exit codes](/lsf-scripts/mail-admin-on-job-failure/) Some exit codes point at the platform rather than the user's program: a wrapper that could not reach the license server, a filesystem error, a bus error.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
