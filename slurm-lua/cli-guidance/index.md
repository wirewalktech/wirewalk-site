---
layout: resource
title: "Slurm: cli_filter hints and logging"
seo_title: "Slurm cli_filter hints and logging: 13 scripts"
description: "Print advice, record submissions and show job information from the client side. 13 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/cli-guidance/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Print advice, record submissions and show job information from the client side."
no_contact: true
---
13 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Print the job id and a status command after submit](/slurm-lua/cli-log-submission/) After a successful submission, print the job id with the exact squeue and scancel commands for it.
- [Warn about long interactive pty sessions](/slurm-lua/cli-warn-pty-long-time/) Print advice when srun --pty is combined with a time limit over an hour.
- [Explain bare-number --time values](/slurm-lua/cli-warn-time-as-minutes/) When --time is a bare number, tell the user it was read as minutes and show the equivalent in days and hours.
- [Keep a per-user history of submissions](/slurm-lua/cli-record-submission-history/) Append each submission to a history file in the user's home directory: time, job id, command type, directory and script.
- [Show the core-hours a job could consume](/slurm-lua/cli-show-core-hours/) Before submitting, print the maximum core-hours the request could use, from tasks, CPUs per task and time limit.
- [Show a site notice in the client before submit](/slurm-lua/cli-show-notice/) Print the first lines of a notice file each time a user runs sbatch or salloc.
- [Dump client options as JSON on demand](/slurm-lua/cli-debug-dump-options/) When a debug environment variable is set, print every option the client is about to send, as JSON.
- [Warn about GPU jobs with a single CPU](/slurm-lua/cli-warn-gpu-without-cpus/) Point out GPU requests that leave the CPU count at one.
- [Write the new job id to a file](/slurm-lua/cli-write-job-id-file/) After submission, write the job id to the file named in an environment variable.
- [Suggest --gpus instead of --gres=gpu](/slurm-lua/cli-suggest-gpus-option/) Tell users who write --gres=gpu:N about the newer --gpus family of options, which also enable --cpus-per-gpu and --mem-per-gpu.
- [Ask users to double-check very large requests](/slurm-lua/cli-warn-large-request/) Print a prominent note when the node or task count is far above typical, so a stray zero is noticed before the job sits at the top of the queue.
- [Remind users that output directories are not created](/slurm-lua/cli-warn-no-output-dir/) When --output names a subdirectory, remind the user that Slurm does not create it.
- [Send a syslog line for every client submission](/slurm-lua/cli-syslog-submissions/) Log each successful submission to the login node's syslog with user, job id and command type.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
