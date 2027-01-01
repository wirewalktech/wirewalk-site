---
layout: resource
title: "Slurm: Admin utilities"
seo_title: "Slurm admin utilities: 12 scripts"
description: "Small Lua command-line tools built on squeue, sinfo, sacct and scontrol. 12 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/admin-tools/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Small Lua command-line tools built on squeue, sinfo, sacct and scontrol."
no_contact: true
---
12 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Summarize the queue by user](/slurm-lua/queue-summary-by-user/) Print running and pending job counts and CPUs for each user, busiest first.
- [Count pending jobs by reason](/slurm-lua/pending-reasons-summary/) Tabulate the reasons jobs are pending, most common first.
- [List drained and down nodes with reason and age](/slurm-lua/drained-nodes-report/) Print every drained or down node with its reason, who set it and how many days ago, oldest first.
- [Find jobs that have been pending for a long time](/slurm-lua/long-pending-jobs/) List jobs that have waited longer than a threshold, with their reason.
- [Show CPU utilization per partition](/slurm-lua/partition-utilization/) Print allocated, idle and unavailable CPUs for each partition with a percentage and a small bar.
- [Report GPU nodes that are idle](/slurm-lua/idle-gpu-report/) List nodes that have GPUs and are currently idle, with their GPU type and count.
- [Report how well users estimate walltime](/slurm-lua/user-time-limit-accuracy/) For each user, compare elapsed time with requested time over recently completed jobs and print the average percentage used.
- [Find jobs stuck in the completing state](/slurm-lua/completing-jobs-report/) List jobs that have been in CG (completing) state longer than a few minutes, with their nodes.
- [Expand a Slurm hostlist expression in pure Lua](/slurm-lua/expand-hostlist/) Expand hostlist expressions such as node[001-003,007],gpu[1-2] into one name per line without calling scontrol.
- [Lint a batch script before submitting it](/slurm-lua/sbatch-script-lint/) Check a batch script for the mistakes that waste the most queue time: Windows line endings, a missing shebang, directives after the first command, no time limit and mistyped #SBATCH lines.
- [Check slurm.conf for common omissions](/slurm-lua/slurm-conf-lint/) Read slurm.conf and report settings that are commonly forgotten or left at risky defaults, such as missing health checks, no task plugin or unlimited job arrays.
- [Print upcoming reservations as a calendar](/slurm-lua/reservation-calendar/) List reservations starting in the next days in time order with their nodes and duration.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
