---
layout: resource
title: "PBS: Licenses"
seo_title: "PBS licenses: 2 scripts"
description: "Hooks and scheduler helper scripts for software license requests and license availability. 2 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/licenses/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks and scheduler helper scripts for software license requests and license availability."
no_contact: true
---
2 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Add missing license requests to PBS jobs](/pbs-hooks/require-license-request/) A job that starts without a license seat sits idle on its nodes or fails after queueing for hours.

## PBS admin utility

- [Report free FlexLM licenses to the PBS scheduler](/pbs-hooks/license-count-for-server-dyn-res/) The PBS scheduler can query a script each cycle for the current value of a resource.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
