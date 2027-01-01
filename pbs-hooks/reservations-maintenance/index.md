---
layout: resource
title: "PBS: Reservations and maintenance windows"
seo_title: "PBS reservations and maintenance windows: 5 scripts"
description: "Reservation policy hooks and guards that keep jobs from running into planned maintenance. 5 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/reservations-maintenance/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Reservation policy hooks and guards that keep jobs from running into planned maintenance."
no_contact: true
---
5 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS resvsub hook

- [Cap the size and length of PBS reservations](/pbs-hooks/cap-reservation-size-and-duration/) An unrestricted pbs_rsub lets one user fence off the cluster for a week.
- [Restrict who can create PBS reservations](/pbs-hooks/restrict-reservation-creators/) Reservations take resources out of the scheduler's hands, so most sites want them created by staff or by a few trusted project leads.

## PBS modifyresv hook

- [Stop users extending PBS reservations](/pbs-hooks/lock-reservation-times/) Limits checked when a reservation is created can be undone with pbs_ralter.

## PBS runjob hook

- [Keep PBS jobs from running into a maintenance window](/pbs-hooks/hold-jobs-crossing-maintenance/) Jobs that are still running when maintenance starts have to be killed.

## PBS queuejob hook

- [Freeze PBS job submission with a flag file](/pbs-hooks/submission-freeze-switch/) During a filesystem outage or an upgrade you want to stop new jobs arriving without stopping the server or editing every queue.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
