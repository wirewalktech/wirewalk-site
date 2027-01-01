---
layout: resource
title: "LSF: Submission validation"
seo_title: "LSF submission validation: 15 scripts"
description: "esub scripts that reject jobs with missing or oversized run limits, memory, slots or malformed options. 15 LSF scripts with code, settings and install steps."
permalink: /lsf-scripts/submission-validation/
parent_url: /lsf-scripts/
parent_title: "LSF esub and elim scripts"
nav_section: guides
eyebrow: "LSF esub and elim scripts"
summary: "esub scripts that reject jobs with missing or oversized run limits, memory, slots or malformed options."
no_contact: true
---
15 scripts. Each page has the full source, its settings and install steps.

- [Require a run limit on every LSF job](/lsf-scripts/require-run-limit/) Jobs without a run limit are assumed to run forever, so LSF cannot backfill around them or tell users when work will start.
- [Cap the LSF run limit per queue with a clear message](/lsf-scripts/cap-run-limit-by-queue/) When a run limit exceeds the queue's RUNLIMIT, bsub answers with a one-line error that does not say what the limit is.
- [Require a memory request on every LSF job](/lsf-scripts/require-memory-request/) A job that reserves no memory can be dispatched to a host that is already full, and the host then swaps or the OOM killer picks a victim.
- [Reject LSF memory limits larger than any host](/lsf-scripts/cap-memory-limit/) A job that asks for more memory than any host has never starts, and its pending reason is easy to miss.
- [Cap the slots a single LSF job can request](/lsf-scripts/cap-slots-per-job/) A very large parallel request sits at the head of the queue while LSF reserves slots for it, delaying everything behind.
- [Keep LSF jobs in the SMP queue on one host](/lsf-scripts/require-single-host-span/) A threaded program submitted with -n 16 and no span can be given slots on several hosts, where it runs 16 threads on the first host's 4 slots.
- [Allow LSF job submission only from login hosts](/lsf-scripts/restrict-submit-hosts/) Jobs that call bsub from inside a job can multiply without anyone noticing until the queue is full.
- [Block root and system accounts from submitting LSF jobs](/lsf-scripts/block-root-submissions/) Jobs submitted as root or a service account run with that identity on the execution hosts and leave files ordinary cleanup cannot touch.
- [Stop LSF users pinning jobs to specific hosts](/lsf-scripts/restrict-host-selection/) Users who learn which hosts are fastest start pinning every job to them with -m, which unbalances the cluster and breaks when those hosts are down.
- [Block bsub -x exclusive jobs outside chosen LSF queues](/lsf-scripts/block-exclusive-jobs/) A one-slot job submitted with -x occupies a whole host while accounting shows one slot.
- [Stop LSF users changing run limits with bmod](/lsf-scripts/block-bmod-run-limit-increase/) Limits checked at submission can be undone a minute later with bmod -W.
- [Limit how far ahead LSF jobs can be scheduled to start](/lsf-scripts/cap-deferred-start-time/) Jobs parked months ahead with -b count against pending limits, outlive the environment they were written for and are usually forgotten.
- [Require rerunnable jobs in a preemptable LSF queue](/lsf-scripts/require-rerunnable-in-preemptable-queue/) A low-priority queue that gives way by requeueing jobs only works if its jobs can restart from the beginning.
- [Block job-level pre-exec and post-exec commands in LSF](/lsf-scripts/block-user-pre-exec/) A user pre-exec command that exits non-zero sends the job back to the queue to be tried on the next host, and the next, so one bad script churns through the cluster.
- [Stop LSF users requesting admin-only resources](/lsf-scripts/block-reserved-resources-in-resreq/) Boolean resources used to tag special hosts, and shared resources used for internal bookkeeping, are visible to every user in lsinfo.

## Other categories

[Defaults and auto-fill](/lsf-scripts/defaults-autofill/) · [Queue routing](/lsf-scripts/queue-routing/) · [Projects and accounting](/lsf-scripts/accounting-projects/) · [Priority and fairness guards](/lsf-scripts/priority-fairness/) · [GPU policy](/lsf-scripts/gpu-policy/) · [Job arrays and interactive jobs](/lsf-scripts/arrays-interactive/) · [Naming, paths and mail hygiene](/lsf-scripts/hygiene/) · [Reservations and maintenance windows](/lsf-scripts/reservations-maintenance/) · [Licenses](/lsf-scripts/licenses/) · [Pre-exec and post-exec](/lsf-scripts/node-setup-cleanup/) · [External load indices (elim)](/lsf-scripts/load-indices/) · [Host health checks](/lsf-scripts/health-checks/) · [Audit logging and notifications](/lsf-scripts/audit-notify/) · [Energy and power](/lsf-scripts/energy-power/) · [Containers](/lsf-scripts/containers/) · [Job starters](/lsf-scripts/job-starters/) · [Admin utilities](/lsf-scripts/admin-utilities/)

[All lsf esub and elim scripts](/lsf-scripts/) · [Download everything (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz)
