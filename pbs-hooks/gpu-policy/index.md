---
layout: resource
title: "PBS: GPU policy"
seo_title: "PBS gpu policy: 8 scripts"
description: "Hooks that validate GPU requests, keep CPU-only work off GPU nodes and check GPU health on the execution host."
permalink: /pbs-hooks/gpu-policy/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that validate GPU requests, keep CPU-only work off GPU nodes and check GPU health on the execution host."
no_contact: true
---
8 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Keep CPU-only jobs out of the PBS GPU queue](/pbs-hooks/require-gpu-request-in-gpu-queue/) GPU nodes have plenty of cores, so CPU-only jobs submitted to the GPU queue run fine and leave the GPUs idle but unreachable.
- [Cap GPUs per job and per chunk in PBS](/pbs-hooks/cap-gpus-per-job/) GPUs are the scarcest resource on most clusters, and a single job asking for all of them blocks everyone else for its whole walltime.
- [Enforce a CPU-to-GPU ratio in PBS GPU requests](/pbs-hooks/enforce-cpus-per-gpu/) A chunk that takes one GPU and most of a node's cores leaves the node's other GPUs with no cores to serve them.

## PBS execjob_begin hook

- [Check GPU health on the node before a PBS job starts](/pbs-hooks/check-gpus-before-job/) A GPU that has fallen off the bus makes every job sent to that node fail in its first seconds, and the scheduler keeps sending more.

## PBS execjob_end hook

- [Kill a PBS job's leftover GPU processes at job end](/pbs-hooks/kill-leftover-gpu-processes/) Processes that detach from the job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory.

## PBS exechost_periodic hook

- [Publish GPU health as a PBS node resource](/pbs-hooks/publish-gpu-health/) GPU faults usually show up as rising ECC counts or temperatures before jobs start failing.

## PBS exechost_startup hook

- [Set a PBS node's GPU count when MoM starts](/pbs-hooks/detect-gpu-count-at-startup/) Hand-maintained ngpus values drift from reality after hardware swaps, and a node that advertises a GPU it no longer has fails jobs.

## PBS execjob_begin and execjob_end hook

- [Set GPUs to exclusive-process mode for PBS jobs](/pbs-hooks/set-gpu-exclusive-process-mode/) In the default compute mode several processes can open the same GPU, so a stray process silently shares it with the job.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
