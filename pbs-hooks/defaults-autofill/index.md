---
layout: resource
title: "PBS: Defaults and auto-fill"
seo_title: "PBS defaults and auto-fill: 11 scripts"
description: "Hooks that fill in missing walltime, memory, placement and environment values so users do not have to. 11 PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/defaults-autofill/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that fill in missing walltime, memory, placement and environment values so users do not have to."
no_contact: true
---
11 scripts. Each page has the full source, its settings and install steps.

## PBS queuejob hook

- [Set a default PBS walltime per queue](/pbs-hooks/default-walltime-by-queue/) Without a walltime the scheduler assumes the queue maximum, which blocks backfill around the job.
- [Fill in PBS memory from cores when none is requested](/pbs-hooks/default-mem-per-cpu/) Users who only think in cores submit chunks with no memory, and the scheduler then packs them as if they use none.
- [Set a default PBS place spec per queue](/pbs-hooks/default-place-by-queue/) The server-wide default placement suits either packed serial work or scattered MPI work, not both.
- [Set the PBS project from the user's Unix group](/pbs-hooks/default-project-from-group/) Jobs submitted without -P carry the placeholder project and fall out of usage reports.
- [Join PBS stdout and stderr by default](/pbs-hooks/join-output-by-default/) By default every job writes separate .o and .e files, which doubles file counts on shared filesystems and splits error messages from their context.
- [Turn long PBS jobs into shrink-to-fit jobs](/pbs-hooks/enable-shrink-to-fit/) Checkpointing jobs can use whatever time is free before a reservation or maintenance window, but only if they are submitted as shrink-to-fit.
- [Let large PBS jobs tolerate node failures at start](/pbs-hooks/tolerate-node-failures-for-large-jobs/) The more nodes a job spans, the more likely one of them fails its prologue or join and sends the whole job back to the queue.
- [Run PBS jobs in a private sandbox per queue](/pbs-hooks/set-sandbox-private-by-queue/) Jobs that run in the home directory leave temporary files behind and collide with each other.
- [Set a site umask for PBS job output files](/pbs-hooks/set-default-job-umask/) MoM creates a job's stdout and stderr with umask 077 unless the job carries a umask attribute, so teammates cannot read each other's output.

## PBS execjob_launch hook

- [Set OMP_NUM_THREADS from the PBS allocation](/pbs-hooks/set-omp-threads-at-launch/) OpenMP and BLAS libraries default to one thread per core on the whole node, so a 4-core job on a 128-core node starts 128 threads.
- [Export site variables into every PBS job](/pbs-hooks/export-site-variables-at-launch/) Site paths and cluster names change over time and user scripts hard-code them.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
