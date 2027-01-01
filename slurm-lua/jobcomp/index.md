---
layout: resource
title: "Slurm: Job completion records"
seo_title: "Slurm job completion records: 20 scripts"
description: "jobcomp/lua scripts that log, export and react to finished jobs. 20 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/jobcomp/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "jobcomp/lua scripts that log, export and react to finished jobs."
no_contact: true
---
20 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Write a one-line text record per finished job](/slurm-lua/jobcomp-text-log/) Append a readable one-line record for each finished job to a local file: id, user, account, partition, state, elapsed time, CPUs and node list.
- [Write finished jobs as JSON lines](/slurm-lua/jobcomp-jsonl/) Append one JSON object per finished job to a local file for a log shipper such as Filebeat or Vector to pick up.
- [Write finished jobs to a CSV file](/slurm-lua/jobcomp-csv/) Append a CSV row per finished job, with a header when the file is new.
- [Log only jobs that did not complete cleanly](/slurm-lua/jobcomp-failed-jobs-log/) Record failed, timed out, out-of-memory and node-failure jobs in their own file with the exit code and reason.
- [Keep a list of out-of-memory jobs](/slurm-lua/jobcomp-oom-log/) Append every job that ended in OUT_OF_MEMORY to a file with its memory allocation, so repeat offenders and under-sized defaults stand out.
- [Log jobs killed at their time limit](/slurm-lua/jobcomp-timeout-report/) Record each job that hit its time limit, with the limit it had.
- [Detect floods of very short jobs](/slurm-lua/jobcomp-short-job-detector/) Count jobs per user that ran for less than a minute and log a warning at each multiple of a threshold.
- [Track which nodes failed under jobs](/slurm-lua/jobcomp-node-fail-tracker/) Append the node list of every job that ended in NODE_FAIL or BOOT_FAIL to a file.
- [Keep a GPU-hours ledger by account](/slurm-lua/jobcomp-gpu-hours-ledger/) Append GPU-hours for each finished GPU job to a ledger file, keyed by account and user.
- [Write core-hours per account to daily files](/slurm-lua/jobcomp-core-hours-daily/) Append core-hours for each finished job to a file named for the day, one line per job.
- [Log how much of the time limit each job used](/slurm-lua/jobcomp-walltime-accuracy/) Log jobs that used only a small fraction of their requested walltime.
- [Add wait and run time to the admin comment](/slurm-lua/jobcomp-tag-admin-comment/) Write queue wait and run time into each finished job's admin comment, where it is stored with the accounting record and shows up in sacct without any extra tooling.
- [Log queue wait time per job](/slurm-lua/jobcomp-queue-wait-log/) Append queue wait time for every started job, with partition and QOS.
- [Spool failed-job notices for an external mailer](/slurm-lua/jobcomp-spool-failure-notices/) Drop a small file per failed job into a spool directory for a separate service to turn into a ticket, chat message or email.
- [Flag jobs that keep getting requeued](/slurm-lua/jobcomp-requeue-counter/) Log a warning when a job finishes a run with a high restart count.
- [Export job completion counters for Prometheus](/slurm-lua/jobcomp-prometheus-textfile/) Keep per-state job counters in memory and rewrite a node_exporter textfile at intervals.
- [Warn about users with a streak of failed jobs](/slurm-lua/jobcomp-user-failure-streak/) Track consecutive failures per user in memory and log once when a streak reaches a threshold.
- [Log the completion of large jobs](/slurm-lua/jobcomp-large-job-log/) Write a log line whenever a job above a node or GPU threshold finishes, with its state and run time.
- [Log job start events](/slurm-lua/jobcomp-start-events/) Log a line when each job starts, using the optional job start event.
- [Audit job hold and release events](/slurm-lua/jobcomp-hold-release-audit/) Record every hold and release with the job's owner and the state reason, giving an audit trail of who is holding what and why.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
