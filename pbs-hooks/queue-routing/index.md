---
layout: resource
title: "PBS: Queue routing"
seo_title: "PBS queue routing: 9 scripts"
description: "Hooks that place jobs in the right queue from their resource request and control who can move jobs between queues."
permalink: /pbs-hooks/queue-routing/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that place jobs in the right queue from their resource request and control who can move jobs between queues."
no_contact: true
---
9 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Route PBS jobs that request GPUs to the GPU queue](/pbs-hooks/route-gpu-jobs-to-gpu-queue/) Users forget -q gpu, and a GPU request in a CPU queue either never runs or runs with the wrong limits.
- [Route PBS jobs to short, medium or long queues](/pbs-hooks/route-by-walltime/) Most users submit everything to the default queue, so short jobs wait behind long ones even when a short queue exists.
- [Route high-memory PBS jobs to the himem queue](/pbs-hooks/route-large-memory-jobs/) High-memory nodes are few, so they should run only the jobs that cannot fit elsewhere.
- [Route PBS jobs by total core count](/pbs-hooks/route-by-core-count/) Serial and small threaded jobs fragment the nodes that large MPI jobs need.
- [Route PBS jobs to a queue by Unix group](/pbs-hooks/route-by-unix-group/) Groups that bought nodes expect their jobs to land on them without remembering a queue name.
- [Force PBS submissions through the routing queue](/pbs-hooks/block-direct-submission-to-execution-queues/) When users submit straight to an execution queue they skip the routing rules that sort jobs by size and time.
- [Route interactive PBS jobs to the interactive queue](/pbs-hooks/route-interactive-jobs/) Interactive sessions need to start within seconds, which only works on a small pool kept free of batch work.

## PBS movejob hook

- [Control which PBS queues users can qmove jobs into](/pbs-hooks/restrict-qmove-destinations/) qmove lets a user sidestep the checks made at submission by moving a queued job into a queue with looser limits.
- [Re-check walltime and size limits on PBS qmove](/pbs-hooks/recheck-limits-on-qmove/) Limits enforced in a queuejob hook are checked once, at submission.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
