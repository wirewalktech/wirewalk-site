---
layout: resource
title: "PBS: Priority and fairness guards"
seo_title: "PBS priority and fairness guards: 7 scripts"
description: "Hooks that cap user priority, throttle submissions and stop one user from monopolizing a queue. 7 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/priority-fairness/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that cap user priority, throttle submissions and stop one user from monopolizing a queue."
no_contact: true
---
7 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob and modifyjob hook

- [Cap the priority users can give their own PBS jobs](/pbs-hooks/cap-user-priority/) If the job sort formula includes job priority, any user can jump the queue with qsub -p 1023.

## PBS queuejob hook

- [Limit the core-hours one user can have queued in PBS](/pbs-hooks/limit-queued-core-hours-per-user/) Job-count limits treat a one-core test and a thousand-core week the same.
- [Throttle PBS job submissions per user per minute](/pbs-hooks/throttle-submission-rate/) A shell loop that calls qsub thousands of times can make the server unresponsive for everyone.
- [Reject accidental duplicate PBS submissions](/pbs-hooks/reject-duplicate-queued-jobs/) A script run twice or a retry loop without a check leaves pairs of identical jobs that waste allocation and overwrite each other's output.
- [Block PBS submissions from suspended users](/pbs-hooks/block-suspended-users/) When an account is suspended for policy or security reasons the user should get a clear message, not a silent ACL denial.
- [Limit which PBS jobs an urgent queue may preempt](/pbs-hooks/set-preempt-targets-for-urgent-queue/) By default a high-priority job may preempt any lower-priority job, including long production runs.

## PBS runjob hook

- [Start large PBS jobs only outside business hours](/pbs-hooks/defer-large-jobs-to-off-hours/) Draining nodes for one huge job during the day leaves the cluster idle just when interactive and short work is busiest.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
