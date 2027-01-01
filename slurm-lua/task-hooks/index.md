---
layout: resource
title: "Slurm: Task and srun prolog and epilog"
seo_title: "Slurm task and srun prolog and epilog: 9 scripts"
description: "Per-task and per-step programs that run as the user. 9 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/task-hooks/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Per-task and per-step programs that run as the user."
no_contact: true
---
9 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## Slurm TaskProlog in Lua

- [Point TMPDIR at the job's scratch directory](/slurm-lua/taskprolog-set-tmpdir/) Export TMPDIR for every task so temporary files go to the job's private scratch directory instead of the shared /tmp.
- [Export OMP_NUM_THREADS from the task's CPU count](/slurm-lua/taskprolog-omp-threads/) Set OMP_NUM_THREADS to the CPUs allocated to each task when the user has not set it, so threaded programs match their allocation by default.
- [Move the CUDA and framework caches to scratch](/slurm-lua/taskprolog-cuda-cache-path/) For GPU tasks, export cache locations for the CUDA JIT, PyTorch and Hugging Face under the user's scratch space, keeping many gigabytes of cache out of home directories.
- [Print a job banner at the top of the output](/slurm-lua/taskprolog-job-banner/) Print a short header into the job's output from the first task of the batch step: job id, nodes, CPUs and start time.
- [Unset proxy variables inside jobs](/slurm-lua/taskprolog-unset-proxy/) Remove http_proxy and related variables from every task's environment on clusters where compute nodes reach the network directly and a login-node proxy setting only breaks things.
- [Export a SCRATCH variable for each job](/slurm-lua/taskprolog-scratch-variable/) Export SCRATCH and JOB_SCRATCH pointing at the user's shared scratch space and a per-job subdirectory, so scripts can be written without hard-coded paths.
- [Show each task's CPU binding in the job output](/slurm-lua/taskprolog-print-binding/) Print the CPU list each task is bound to at the top of the output when a debug variable is set.

## Slurm TaskEpilog in Lua

- [Remove per-task temporary files after each task](/slurm-lua/taskepilog-clean-task-files/) Delete temporary files a task created under a per-task name in the job's scratch directory when the task ends, so long multi-step jobs do not accumulate them.

## Slurm SrunProlog in Lua

- [Log each srun step launch on the submit host](/slurm-lua/srunprolog-log-step/) Write a syslog line on the host where srun runs each time a step is launched, with job and step ids.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
