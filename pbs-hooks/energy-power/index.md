---
layout: resource
title: "PBS: Energy and power"
seo_title: "PBS energy and power: 4 scripts"
description: "Hooks that measure job energy, publish node power draw and manage CPU frequency governors. 4 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/energy-power/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that measure job energy, publish node power draw and manage CPU frequency governors."
no_contact: true
---
4 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS execjob_begin and execjob_end hook

- [Switch the CPU governor when PBS jobs start and end](/pbs-hooks/set-cpu-governor-for-jobs/) Idle nodes waste power under the performance governor, and busy nodes lose speed under a power-saving one.

## PBS execjob_begin and execjob_epilogue hook

- [Record the CPU energy used by each PBS job](/pbs-hooks/record-job-energy/) Energy per job is the basis for any efficiency report or energy-aware charging, and on Intel and AMD nodes the CPU packages already count it.

## PBS exechost_periodic hook

- [Publish each PBS node's power draw as a resource](/pbs-hooks/publish-node-power-draw/) To manage a power budget you first need to see power next to the scheduler's view of each node.

## PBS runjob hook

- [Delay large PBS jobs while the cluster is near its power cap](/pbs-hooks/guard-cluster-power-cap/) Sites with a contracted power limit or limited cooling need the scheduler to stop adding load when draw is high.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
