---
layout: resource
title: "LSF: Priority and fairness guards"
seo_title: "LSF priority and fairness guards: 4 scripts"
description: "esub and epsub scripts that cap user priority, throttle submissions and limit pending jobs. 4 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/priority-fairness/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub and epsub scripts that cap user priority, throttle submissions and limit pending jobs."
no_contact: true
---
4 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Cap the priority users can give their own LSF jobs](/lsf-scripts/cap-user-priority/) With user-assigned job priority enabled, everyone soon submits at the maximum and the feature stops meaning anything.
- [Throttle LSF job submissions per user per minute](/lsf-scripts/throttle-submission-rate/) A shell loop that calls bsub ten thousand times slows mbatchd for everyone.
- [Block LSF submissions from suspended users](/lsf-scripts/block-suspended-users/) When an account is suspended from the batch system the user should see why, not a bare permission error.
- [Start large LSF jobs only outside business hours](/lsf-scripts/defer-large-jobs-to-off-hours/) Reserving slots for one very large job during the day idles hosts just when short and interactive work is busiest.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
