---
layout: resource
title: "LSF: Defaults and auto-fill"
seo_title: "LSF defaults and auto-fill: 8 scripts"
description: "esub scripts that fill in missing bsub options such as run limit, memory, output files and application profile."
permalink: /lsf-scripts/defaults-autofill/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub scripts that fill in missing bsub options such as run limit, memory, output files and application profile."
no_contact: true
---
8 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Set a default LSF run limit per queue](/lsf-scripts/default-run-limit-by-queue/) A job with no run limit is treated as endless, so nothing can be backfilled around it.
- [Add a default memory reservation to LSF jobs](/lsf-scripts/default-memory-reservation/) Users who only think in cores submit jobs that reserve no memory, and LSF then packs them onto hosts as if they used none.
- [Give LSF jobs an output file instead of mailing output](/lsf-scripts/default-output-file/) A batch job submitted without -o has its whole output mailed to the user when it ends.
- [Set the LSF project from the user's Unix group](/lsf-scripts/default-project-from-group/) Jobs submitted without -P are recorded under the project named default and drop out of per-project reports.
- [Disable core dumps for LSF jobs by default](/lsf-scripts/default-core-limit-zero/) A crashing MPI job can write one multi-gigabyte core file per rank into a shared directory.
- [Pick the LSF application profile from the command name](/lsf-scripts/set-app-profile-from-command/) Application profiles carry the right run limits, pre-exec steps and resource requirements for a code, but only if users remember -app.
- [Set OMP_NUM_THREADS from the LSF slot count](/lsf-scripts/set-thread-count-from-slots/) OpenMP programs start one thread per core of the host unless told otherwise, so a 4-slot job on a 64-core host runs 64 threads.
- [Put every LSF job in a per-user job group](/lsf-scripts/default-job-group/) Job groups let you cap running jobs per group and act on many jobs at once, but only jobs submitted with -g belong to one.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
