---
layout: resource
title: "LSF: Reservations and maintenance windows"
seo_title: "LSF reservations and maintenance windows: 2 scripts"
description: "Advance reservation checks and guards that keep jobs out of planned maintenance. 2 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/reservations-maintenance/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "Advance reservation checks and guards that keep jobs out of planned maintenance."
no_contact: true
---
2 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Freeze LSF job submission with a flag file](/lsf-scripts/submission-freeze-switch/) During a filesystem outage or an upgrade you want to stop new jobs arriving without shutting down mbatchd or closing every queue.
- [Keep LSF jobs from running into a maintenance window](/lsf-scripts/hold-jobs-crossing-maintenance/) Jobs still running when maintenance begins have to be killed.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
