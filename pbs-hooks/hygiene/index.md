---
layout: resource
title: "PBS: Naming, paths and mail hygiene"
seo_title: "PBS naming, paths and mail hygiene: 7 scripts"
description: "Hooks that keep job names, output paths, shells, environment variables and mail settings sane. 7 tested PBS scripts with code, settings and install steps."
permalink: /pbs-hooks/hygiene/
parent_url: /pbs-hooks/
parent_title: "PBS hook scripts"
nav_section: guides
eyebrow: "PBS hook scripts"
summary: "Hooks that keep job names, output paths, shells, environment variables and mail settings sane."
no_contact: true
---
7 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## PBS queuejob hook

- [Enforce a naming pattern for PBS jobs](/pbs-hooks/sanitize-job-name/) Job names end up in output file names, accounting records and monitoring dashboards.
- [Reject PBS jobs whose output cannot be delivered](/pbs-hooks/restrict-output-paths/) A job submitted from /tmp on a login node, or with -o pointing there, runs to completion and then loses its output because that path does not exist on the compute node.
- [Set a deliverable mail address on PBS jobs](/pbs-hooks/default-mail-address/) When a job requests mail but gives no address, PBS sends to the job owner at the submission host, which usually bounces on a cluster.
- [Stop per-subjob mail from large PBS job arrays](/pbs-hooks/strip-subjob-mail-for-arrays/) With -m bej every subjob of an array sends its own begin and end mail.
- [Restrict the shells PBS jobs may request](/pbs-hooks/restrict-job-shell/) A -S path that exists on the user's laptop or on the login node but not on the compute nodes makes the job die at start with no output.
- [Reject PBS jobs that export LD_PRELOAD and similar](/pbs-hooks/reject-dangerous-env-vars/) qsub -V from a remote desktop or wrapper session copies variables like LD_PRELOAD that point at libraries missing on the compute nodes, and every command in the job then prints errors or crashes.

## PBS queuejob and modifyjob hook

- [Restrict PBS job mail to approved domains](/pbs-hooks/restrict-mail-domains/) qsub -M accepts any address, which turns a job array with mail enabled into a way to flood an external mailbox from your mail relay.

## Other categories

[Submission validation](/pbs-hooks/submission-validation/) · [Defaults and auto-fill](/pbs-hooks/defaults-autofill/) · [Queue routing](/pbs-hooks/queue-routing/) · [Accounts and projects](/pbs-hooks/accounting-projects/) · [Priority and fairness guards](/pbs-hooks/priority-fairness/) · [GPU policy](/pbs-hooks/gpu-policy/) · [Job arrays and interactive jobs](/pbs-hooks/arrays-interactive/) · [Reservations and maintenance windows](/pbs-hooks/reservations-maintenance/) · [Licenses](/pbs-hooks/licenses/) · [Node setup and cleanup](/pbs-hooks/node-setup-cleanup/) · [Node health and custom resources](/pbs-hooks/health-load/) · [Accounting, audit and notifications](/pbs-hooks/audit-notify/) · [Energy and power](/pbs-hooks/energy-power/) · [Containers](/pbs-hooks/containers/) · [Admin utilities](/pbs-hooks/admin-utilities/)

[All pbs hook scripts](/pbs-hooks/) · [Download everything (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz)
