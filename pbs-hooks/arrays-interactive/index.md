---
layout: resource
title: "PBS: Job arrays and interactive jobs"
seo_title: "PBS job arrays and interactive jobs: 6 scripts"
description: "Limits and defaults for job arrays and interactive sessions. 6 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/arrays-interactive/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Limits and defaults for job arrays and interactive sessions."
no_contact: true
---
6 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Cap the size of PBS job arrays](/pbs-hooks/cap-array-size/) The server-wide max_array_size applies to every queue alike and reports a bare error.
- [Give large PBS job arrays a default concurrency limit](/pbs-hooks/default-array-run-limit/) An array of thousands of subjobs with no concurrency limit starts on every free slot the moment it is eligible.
- [Block job arrays in selected PBS queues](/pbs-hooks/block-arrays-in-queues/) Debug and interactive queues promise a fast start for one small job per person.
- [Cap and default the walltime of interactive PBS jobs](/pbs-hooks/cap-interactive-walltime/) Interactive sessions are often left open and idle, holding cores or GPUs for days.
- [Limit concurrent interactive PBS sessions per user](/pbs-hooks/limit-interactive-sessions-per-user/) Queue run limits only work when interactive jobs live in one queue.

## PBS exechost_periodic hook

- [End idle interactive PBS jobs](/pbs-hooks/kill-idle-interactive-jobs/) Interactive sessions left at a shell prompt overnight hold resources that nobody is using.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
