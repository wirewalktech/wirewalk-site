---
layout: resource
title: "LSF: Host health checks"
seo_title: "LSF host health checks: 3 scripts"
description: "Pre-exec checks and elims that keep jobs off unhealthy hosts. 3 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/health-checks/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "Pre-exec checks and elims that keep jobs off unhealthy hosts."
no_contact: true
---
3 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## LSF pre-exec

- [Check required filesystems in an LSF pre-exec](/lsf-scripts/check-filesystems-pre-exec/) A host that lost its shared filesystem accepts jobs and fails each one in seconds, draining the queue.
- [Check GPU health in an LSF pre-exec](/lsf-scripts/check-gpus-pre-exec/) A GPU that has fallen off the bus makes every job sent to that host fail in its first seconds, and LSF keeps sending more.

## LSF admin utility

- [Close LSF hosts that fail a health check and reopen them](/lsf-scripts/close-hosts-on-failed-health/) Most sites have a host health script; the missing piece is the link to LSF.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
