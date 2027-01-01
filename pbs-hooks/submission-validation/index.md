---
layout: resource
title: "PBS: Submission validation"
seo_title: "PBS submission validation: 17 scripts"
description: "Queuejob and modifyjob hooks that reject malformed or oversized requests before they reach the scheduler."
permalink: /pbs-hooks/submission-validation/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Queuejob and modifyjob hooks that reject malformed or oversized requests before they reach the scheduler."
no_contact: true
---
17 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Require a walltime on every PBS job](/pbs-hooks/require-walltime/) Jobs without a walltime get the queue or server default, which is usually far too long and defeats backfill.
- [Cap PBS job walltime per queue](/pbs-hooks/cap-walltime-by-queue/) The built-in resources_max.walltime check gives users a terse error and no hint about which queue would accept the job.
- [Reject very short PBS jobs outside the debug queue](/pbs-hooks/reject-short-walltime-jobs/) Thousands of one-minute jobs cost more in scheduling and node setup than they do in compute.
- [Require a memory request on every PBS job](/pbs-hooks/require-memory-request/) A job with no memory request is scheduled as if it needs none, so several can land on one node and push it into swap or the OOM killer.
- [Cap memory per CPU in PBS job requests](/pbs-hooks/cap-memory-per-cpu/) A chunk that asks for 1 core and most of a node's memory blocks the other cores on that node, and one that asks for more memory than any node has never runs.
- [Cap the total cores a single PBS job can request](/pbs-hooks/cap-total-cores-per-job/) One oversized request can sit at the top of the queue and hold back everything behind it while the scheduler drains nodes for it.
- [Reject old nodes= and ncpus= PBS requests](/pbs-hooks/require-select-syntax/) Old-style requests are converted by the server with rules most users do not know, and the result often differs from what they meant.
- [Reject PBS chunks larger than any node](/pbs-hooks/reject-oversized-chunks/) A chunk with more ncpus or GPUs than any single node offers stays queued forever with a comment most users never read.
- [Block place=excl on shared PBS queues](/pbs-hooks/block-exclusive-placement/) A two-core job with place=excl holds an entire node and the accounting only shows two cores.
- [Require whole-node core counts in a PBS queue](/pbs-hooks/require-whole-node-core-counts/) In a queue that hands out whole nodes, a chunk of 3 cores still occupies all of them but is charged for 3.
- [Allow PBS job submission only from login nodes](/pbs-hooks/restrict-submit-hosts/) Jobs that submit jobs from compute nodes can multiply without limit and bypass login-node controls.
- [Block root and system accounts from running PBS jobs](/pbs-hooks/block-system-users/) Jobs run as root or as a service account bypass quotas and leave files other users cannot clean up.
- [Cap the size of the environment passed to PBS jobs](/pbs-hooks/cap-exported-environment-size/) qsub -V copies the whole login environment, including shell functions and module state, into every job record.
- [Validate PBS job dependencies at submission](/pbs-hooks/validate-job-dependencies/) A dependency on a job ID that never existed, or that belongs to someone else, leaves the new job held with no obvious reason.
- [Require rerunnable jobs in a preemptible PBS queue](/pbs-hooks/require-rerunnable-in-preempt-queue/) A low-priority queue that is preempted by requeue only works if its jobs can be rerun.

## PBS modifyjob hook

- [Stop users extending PBS walltime with qalter](/pbs-hooks/restrict-qalter-walltime-increase/) If users can qalter walltime upward, every limit checked at submission can be undone a minute later.

## PBS queuejob and modifyjob hook

- [Limit how far ahead PBS jobs can be deferred](/pbs-hooks/cap-deferred-start-time/) Jobs parked months ahead with qsub -a count against queue limits, survive maintenance in odd states and are usually forgotten.

## Other categories

[Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
