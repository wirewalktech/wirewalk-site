---
layout: resource
title: "Slurm: Mail, triggers and alerts"
seo_title: "Slurm mail, triggers and alerts: 7 scripts"
description: "MailProg replacements and strigger programs. 7 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/notifications/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "MailProg replacements and strigger programs."
no_contact: true
---
7 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## Slurm MailProg in Lua

- [MailProg: log notifications instead of mailing](/slurm-lua/mailprog-log-only/) A MailProg replacement that appends each notification to a log file and sends nothing.
- [MailProg: send job notifications to a chat webhook](/slurm-lua/mailprog-webhook/) Post each job notification to a chat webhook instead of email, naming the recipient in the message.
- [MailProg: rate-limit mail per recipient](/slurm-lua/mailprog-rate-limit/) Forward notifications to the real mailer but cap how many each recipient gets per hour, counting in small state files.
- [MailProg: add a job efficiency summary to end-of-job mail](/slurm-lua/mailprog-with-seff/) Send end-of-job notifications with the output of seff in the body, so users see CPU and memory efficiency without having to look it up.
- [MailProg: deliver only to approved mail domains](/slurm-lua/mailprog-domain-filter/) Pass notifications to the real mailer only when the recipient is in an approved domain, and log the rest.

## Slurm strigger program in Lua

- [strigger program: alert when nodes go down](/slurm-lua/strigger-node-down-notify/) A trigger program that records nodes going down, with the reason Slurm holds for each, and sends one summary message.
- [strigger program: alert on controller failover](/slurm-lua/strigger-ctld-failover-notify/) A trigger program that sends an alert when the backup controller takes over, or the primary resumes.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
