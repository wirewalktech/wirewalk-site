---
layout: resource
title: "LSF: GPU policy"
seo_title: "LSF gpu policy: 5 scripts"
description: "esub scripts and execution-side checks for GPU requests and GPU health. 5 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/gpu-policy/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub scripts and execution-side checks for GPU requests and GPU health."
no_contact: true
---
5 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## LSF esub

- [Keep CPU-only jobs out of the LSF GPU queue](/lsf-scripts/require-gpu-request-in-gpu-queue/) GPU hosts have many cores, so CPU-only jobs in the GPU queue run happily and leave the GPUs idle but unreachable.
- [Cap the GPUs one LSF job can request](/lsf-scripts/cap-gpus-per-job/) GPUs are the scarcest resource on most clusters, and one job holding all of them blocks every other user for its whole run limit.
- [Make LSF GPU jobs exclusive by default](/lsf-scripts/force-gpu-exclusive-mode/) In shared mode LSF may place several jobs on one GPU, and the second job then fails with out-of-memory or halves the first one's speed.
- [Require bsub -gpu instead of raw ngpus rusage strings](/lsf-scripts/require-gpu-option-syntax/) GPU requests hidden in a -R rusage string bypass the -gpu handling that sets exclusivity, MPS and GPU affinity, and other policy scripts cannot read them reliably.

## LSF host post-exec

- [Kill an LSF job's leftover GPU processes](/lsf-scripts/kill-leftover-gpu-processes/) Processes that detach from a job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
