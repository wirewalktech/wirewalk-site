---
layout: resource
title: "LSF: Queue routing"
seo_title: "LSF queue routing: 5 scripts"
description: "esub scripts that choose or correct the queue from the job request. 5 tested LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/queue-routing/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub scripts that choose or correct the queue from the job request."
no_contact: true
---
5 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Route LSF jobs that request GPUs to the GPU queue](/lsf-scripts/route-gpu-jobs-to-gpu-queue/) Users forget -q gpu, and a GPU request in a CPU queue pends forever on hosts that have no GPUs.
- [Route LSF jobs to short, normal or long queues by run limit](/lsf-scripts/route-by-run-limit/) Most users submit everything to the default queue, so five-minute jobs wait behind two-day ones even where a short queue exists.
- [Route high-memory LSF jobs to the himem queue](/lsf-scripts/route-large-memory-jobs/) Large-memory hosts are few, so they should run the jobs that fit nowhere else.
- [Route interactive LSF jobs to the interactive queue](/lsf-scripts/route-interactive-jobs/) Interactive sessions need to start at once, which only works on a pool kept free for them.
- [Route LSF jobs by slot count](/lsf-scripts/route-by-slot-count/) Serial jobs scattered over every host fragment the cluster so that large parallel jobs cannot find whole hosts.

## Other categories

[Submission validation](/lsf-scripts/submission-validation/) · [Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
