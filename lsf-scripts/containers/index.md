---
layout: resource
title: "LSF: Containers"
seo_title: "LSF containers: 3 scripts"
description: "esub checks and job starters for container images and container runtimes. 3 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/containers/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub checks and job starters for container images and container runtimes."
no_contact: true
---
3 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## LSF esub

- [Restrict LSF container jobs to approved image locations](/lsf-scripts/validate-container-image/) Container jobs that pull arbitrary images from the internet or pass options such as --privileged bypass the controls on the rest of your software stack.

## LSF host post-exec

- [Remove containers an LSF job left running](/lsf-scripts/remove-leftover-containers/) Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after LSF has cleaned up the job's own processes.

## LSF job starter

- [LSF job starter that runs jobs inside an Apptainer image](/lsf-scripts/apptainer-job-starter/) Users want to run their command in a container without wrapping every job script in the runtime's syntax.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
