---
layout: resource
title: "LSF: Projects and accounting"
seo_title: "LSF projects and accounting: 4 scripts"
description: "esub scripts that require and validate the project, user group or job group a job is charged to. 4 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/accounting-projects/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub scripts that require and validate the project, user group or job group a job is charged to."
no_contact: true
---
4 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Require a project on every LSF job](/lsf-scripts/require-project/) Usage recorded under the default project cannot be charged or reported.
- [Check LSF projects against a membership file](/lsf-scripts/validate-project-membership/) A format check does not stop a user charging work to another group's project.
- [Reject LSF jobs that exceed the project's allocation](/lsf-scripts/check-allocation-balance/) Without a balance check a project can queue far more work than it has hours for and discover it only in the quarterly report.
- [Lock the LSF project and user group after submission](/lsf-scripts/lock-project-on-bmod/) Checking the project at submission means little if bmod -P can swap it afterwards.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
