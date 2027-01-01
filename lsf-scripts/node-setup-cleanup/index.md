---
layout: resource
title: "LSF: Pre-exec and post-exec"
seo_title: "LSF pre-exec and post-exec: 5 scripts"
description: "Queue-level and host-level pre-execution and post-execution scripts for scratch space and cleanup. 5 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/node-setup-cleanup/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "Queue-level and host-level pre-execution and post-execution scripts for scratch space and cleanup."
no_contact: true
---
5 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## LSF pre-exec

- [Create a per-job scratch directory in an LSF pre-exec](/lsf-scripts/create-job-scratch-dir/) Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns.

## LSF post-exec

- [Remove the per-job scratch directory in an LSF post-exec](/lsf-scripts/remove-job-scratch-dir/) Local scratch fills within days if job directories are not removed, and the next job then fails for lack of space.

## LSF host post-exec

- [Kill processes an LSF job left behind on its hosts](/lsf-scripts/kill-stray-job-processes/) Daemonized helpers and detached MPI ranks can outlive the job that started them and take CPU and memory from the next job on the host.
- [Clean a user's /tmp and /dev/shm files after LSF jobs](/lsf-scripts/clean-user-files-in-tmp/) Files left in /dev/shm use memory until the host reboots, and /tmp fills until jobs fail.
- [Drop the page cache after exclusive LSF jobs](/lsf-scripts/drop-page-cache-post-exec/) After an I/O-heavy job most of a host's memory is page cache, spread unevenly across NUMA nodes, and the next job gets remote memory and runs slower.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
