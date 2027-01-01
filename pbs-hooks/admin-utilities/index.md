---
layout: resource
title: "PBS: Admin utilities"
seo_title: "PBS admin utilities: 4 scripts"
description: "Standalone Python command-line helpers for PBS administrators, not hooks. 4 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/admin-utilities/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Standalone Python command-line helpers for PBS administrators, not hooks."
no_contact: true
---
4 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Summarize offline and down PBS nodes with reasons](/pbs-hooks/summarize-offline-nodes/) pbsnodes -l lists unavailable nodes one per line with no sense of which share a cause.
- [Summarize why PBS jobs are waiting](/pbs-hooks/pending-reasons-summary/) With thousands of queued jobs, reading comments one job at a time does not show the pattern.
- [Report PBS core-hours by account from accounting logs](/pbs-hooks/core-hours-by-account/) The accounting directory has one file per day of semicolon and key=value records.
- [Report how well PBS users estimate walltime](/pbs-hooks/walltime-accuracy-by-user/) Backfill works only as well as walltime requests are accurate, and a few users who always ask for the maximum can spoil it for everyone.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Naming, paths and mail hygiene](/pbs-hooks/hygiene/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
