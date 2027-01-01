---
layout: resource
title: "LSF: Job arrays and interactive jobs"
seo_title: "LSF job arrays and interactive jobs: 4 scripts"
description: "Limits for job arrays and interactive sessions. 4 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/arrays-interactive/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "Limits for job arrays and interactive sessions."
no_contact: true
---
4 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Cap the size of LSF job arrays per queue](/lsf-scripts/cap-array-size/) The array size limit in lsb.params is one number for the whole cluster.
- [Give LSF job arrays a default concurrency limit](/lsf-scripts/default-array-slot-limit/) An array of thousands of elements with no slot limit starts on every free slot the moment it becomes eligible.
- [Block job arrays in selected LSF queues](/lsf-scripts/block-arrays-in-queues/) Debug and interactive queues promise a fast start for one small job per person.
- [Cap and default the run limit of interactive LSF jobs](/lsf-scripts/cap-interactive-run-limit/) Interactive sessions get left open and idle, holding slots or GPUs for days.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
