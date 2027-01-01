---
layout: resource
title: "PBS: Node health and custom resources"
seo_title: "PBS node health and custom resources: 9 scripts"
description: "Execution host hooks that check node health, take bad nodes offline and publish custom resource values. 9 PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/health-load/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Execution host hooks that check node health, take bad nodes offline and publish custom resource values."
no_contact: true
---
9 scripts. Each page has the full source, its settings and install steps.

## PBS exechost_periodic hook

- [Run a health script from PBS MoM and offline bad nodes](/pbs-hooks/offline-node-on-failed-health-check/) Most sites already have a node health script; what is missing is the link to the scheduler.
- [Publish free local scratch space as a PBS resource](/pbs-hooks/publish-scratch-free-space/) Jobs that need local scratch fail when they land on a node whose disk is full of someone else's leftovers.
- [Offline PBS nodes with uncorrectable memory errors](/pbs-hooks/check-memory-errors/) A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results.
- [Offline PBS nodes whose InfiniBand link is down](/pbs-hooks/check-infiniband-link/) A node with a dead fabric port still runs serial jobs but hangs every MPI job that includes it.
- [Offline PBS nodes whose clock has drifted](/pbs-hooks/check-clock-drift/) Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything.
- [Flag PBS nodes that are busy but run no jobs](/pbs-hooks/detect-load-without-jobs/) A node with a load of 40 and no jobs is running something that escaped the batch system: leftover processes, a user logged in over ssh, or a runaway daemon.

## PBS exechost_startup hook

- [Publish each PBS node's kernel version as a resource](/pbs-hooks/publish-kernel-version/) During a rolling kernel or driver update some nodes run the old image and some the new.
- [Offline PBS nodes that boot with missing memory](/pbs-hooks/verify-node-memory-at-startup/) A node that trains out a bad DIMM at boot comes up looking healthy with less memory than its peers, and jobs sized for the node type then fail or swap.

## PBS execjob_epilogue hook

- [Record when the kernel OOM killer hit a PBS job](/pbs-hooks/flag-oom-killed-jobs/) A job killed for memory usually just shows exit status 137 and the user assumes the node crashed.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
