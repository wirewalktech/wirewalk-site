---
layout: resource
title: "Slurm: Controller prolog and epilog"
seo_title: "Slurm controller prolog and epilog: 7 scripts"
description: "PrologSlurmctld and EpilogSlurmctld programs that run on the controller around each job. 7 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/controller-hooks/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "PrologSlurmctld and EpilogSlurmctld programs that run on the controller around each job."
no_contact: true
---
7 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## Slurm PrologSlurmctld in Lua

- [Log every job start from the controller](/slurm-lua/prologslurmctld-log-start/) Append a line to a controller-side log each time a job is about to start, with its nodes, partition and account.
- [Create a per-job directory on shared scratch](/slurm-lua/prologslurmctld-create-shared-scratch/) Create a job directory on the shared scratch filesystem from the controller before the job starts, so a multi-node job sees the same path on every node from its first line.
- [Check the license server before starting licensed jobs](/slurm-lua/prologslurmctld-check-license-server/) For jobs that hold a Slurm license, confirm the real license server answers before the job starts.

## Slurm EpilogSlurmctld in Lua

- [Log every job end from the controller](/slurm-lua/epilogslurmctld-log-end/) Append a line per finished job to a controller-side log with its exit code.
- [Remove the per-job shared scratch directory](/slurm-lua/epilogslurmctld-remove-shared-scratch/) Delete the job's directory on shared scratch from the controller once the job has ended.
- [Post failed jobs to a chat webhook](/slurm-lua/epilogslurmctld-notify-webhook/) Send a short message to a chat webhook when a job in a watched partition ends with a non-zero exit code.
- [Archive each batch script when the job ends](/slurm-lua/epilogslurmctld-archive-job-script/) Save the batch script of every finished job into a dated archive directory using scontrol write batch_script.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
