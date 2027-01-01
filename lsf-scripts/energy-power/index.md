---
layout: resource
title: "LSF: Energy and power"
seo_title: "LSF energy and power: 3 scripts"
description: "Scripts that measure job energy, report host power draw and set CPU frequency policy. 3 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/energy-power/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "Scripts that measure job energy, report host power draw and set CPU frequency policy."
no_contact: true
---
3 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## LSF host pre-exec and post-exec

- [Record CPU energy per LSF job with RAPL counters](/lsf-scripts/record-job-energy/) Energy per job is the basis for efficiency reports and energy-aware charging, and on Intel and AMD hosts the CPU packages already count it.
- [Switch the CPU governor around exclusive LSF jobs](/lsf-scripts/set-cpu-governor-pre-post/) Idle hosts waste power under the performance governor, and busy hosts lose speed under a power-saving one.

## LSF elim

- [Report host power draw to LSF with an elim](/lsf-scripts/node-power-elim/) To manage a power budget you first need to see power next to the scheduler's view of each host.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
