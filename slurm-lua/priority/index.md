---
layout: resource
title: "Slurm: Priority, nice and holds"
seo_title: "Slurm priority, nice and holds: 13 scripts"
description: "Adjust nice values, site priority factors and holds at submission. 13 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/priority/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Adjust nice values, site priority factors and holds at submission."
no_contact: true
---
13 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Add a nice value to large job arrays](/slurm-lua/nice-large-arrays/) Lower the priority of big job arrays a little by adding a nice value, so a ten-thousand-task array does not sit in front of everyone's single jobs.
- [Scale nice value with job size](/slurm-lua/nice-by-job-size/) Add a nice value proportional to the CPUs a job requests, nudging small jobs ahead.
- [Apply a nice value by charge account](/slurm-lua/nice-by-account/) Add a fixed nice value to jobs from listed accounts, for example accounts that have used up their allocation but are still allowed to run at the back of the queue.
- [Set the site priority factor by account](/slurm-lua/site-factor-by-account/) Set the site factor of the multifactor priority plugin from a table of accounts.
- [Boost short jobs with the site priority factor](/slurm-lua/site-factor-short-jobs/) Give jobs under a time threshold a site factor bonus so they move through the queue quickly, without defining a separate QOS for them.
- [Hold very large jobs for administrator review](/slurm-lua/hold-large-jobs-for-review/) Accept jobs above a size threshold but submit them held, and tell the user.
- [Ignore user-supplied --priority values](/slurm-lua/block-user-priority-option/) Clear --priority values sent by ordinary users while leaving --hold (priority 0) alone.
- [Scale nice value with requested walltime](/slurm-lua/nice-by-time-limit/) Add nice points in proportion to the hours requested, so that among otherwise equal jobs the shorter ones go first.
- [Copy QOS priority into the site factor](/slurm-lua/site-factor-from-qos-priority/) Set the site factor to a multiple of the job's QOS priority.
- [Boost jobs in the debug partition](/slurm-lua/site-factor-debug-partition/) Give jobs in the debug partition a site factor bonus so test jobs start promptly even when the partition shares nodes with production work.
- [Submit jobs from listed users in held state](/slurm-lua/hold-jobs-for-listed-users/) Hold every job from users named in a file, for example new accounts waiting for training or users under investigation.
- [Cap how much nice a user can add](/slurm-lua/cap-user-nice/) Limit user-supplied positive nice values.
- [Add nice to jobs asking for many GPUs](/slurm-lua/deprioritize-gpu-hoarding/) Add a nice value that grows with the number of GPUs requested, so one-GPU jobs are not stuck behind a wall of eight-GPU submissions from a single group.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
