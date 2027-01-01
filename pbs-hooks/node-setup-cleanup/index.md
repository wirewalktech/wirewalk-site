---
layout: resource
title: "PBS: Node setup and cleanup"
seo_title: "PBS node setup and cleanup: 10 scripts"
description: "Execution host hooks for per-job scratch space, process cleanup, cache drops and job output. 10 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/node-setup-cleanup/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Execution host hooks for per-job scratch space, process cleanup, cache drops and job output."
no_contact: true
---
10 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS execjob_begin and execjob_launch hook

- [Create a per-job scratch directory on PBS nodes](/pbs-hooks/create-job-scratch-dir/) Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns.

## PBS execjob_end hook

- [Remove the per-job scratch directory when a PBS job ends](/pbs-hooks/remove-job-scratch-dir/) Local scratch fills up within days if job directories are not removed, and the next job then fails with no space.
- [Kill processes a PBS job left behind on the node](/pbs-hooks/kill-stray-user-processes/) Daemonized helpers and background tasks can outlive the job that started them and steal CPU and memory from the next job on the node.
- [Clean a user's /tmp and /dev/shm files after PBS jobs](/pbs-hooks/clean-user-files-in-tmp/) Files left in /dev/shm consume memory until the node reboots, and /tmp fills until jobs fail.
- [Drop the page cache after whole-node PBS jobs](/pbs-hooks/drop-page-cache-after-job/) After an I/O-heavy job most of a node's memory is page cache, spread unevenly over NUMA nodes.

## PBS exechost_startup hook

- [Remove stale scratch directories when PBS MoM starts](/pbs-hooks/clean-old-scratch-at-startup/) When a node crashes or MoM is killed, the end-of-job cleanup never runs and scratch directories pile up.

## PBS execjob_begin hook

- [Check required filesystems before a PBS job starts](/pbs-hooks/check-filesystems-before-job/) A node that lost its parallel filesystem mount accepts jobs and fails each one within seconds, draining the queue.

## PBS execjob_epilogue hook

- [Append a resource usage summary to PBS job output](/pbs-hooks/append-usage-summary-to-job-output/) Most users never run qstat -xf on a finished job, so they keep asking for ten times the memory and cores they use.
- [Requeue PBS jobs that exit with infrastructure error codes](/pbs-hooks/rerun-job-on-node-failure/) When a job dies because the node lost a mount or a GPU, the user should not have to notice and resubmit.

## PBS execjob_preterm hook

- [Save a process snapshot before PBS kills a job](/pbs-hooks/snapshot-processes-before-kill/) When a job is killed at its walltime the user asks what it was doing, and by then the processes are gone.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
