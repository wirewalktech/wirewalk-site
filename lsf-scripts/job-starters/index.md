---
layout: resource
title: "LSF: Job starters"
seo_title: "LSF job starters: 3 scripts"
description: "Queue-level job starter wrappers that set up the environment around the user command. 3 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/job-starters/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "Queue-level job starter wrappers that set up the environment around the user command."
no_contact: true
---
3 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [LSF job starter that gives jobs a clean module environment](/lsf-scripts/module-environment-starter/) LSF copies the submission environment into the job, including whatever modules the user had loaded at the time.
- [LSF job starter that sets umask and resource limits](/lsf-scripts/limit-core-and-umask-starter/) Jobs inherit limits and umask from the daemon that starts them, not from the user's login shell, so output files come out with surprising permissions and codes fail on a low stack or file limit.
- [LSF job starter that runs scavenger jobs at low priority](/lsf-scripts/low-priority-nice-starter/) Jobs in an opportunistic queue should not slow down the paying work they share a host with.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
