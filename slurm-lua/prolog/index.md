---
layout: resource
title: "Slurm: Prolog programs"
seo_title: "Slurm prolog programs: 12 scripts"
description: "Lua programs that prepare a node before a job starts. 12 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/prolog/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Lua programs that prepare a node before a job starts."
no_contact: true
---
12 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Create a per-job scratch directory in the Prolog](/slurm-lua/prolog-create-job-scratch/) Create a private scratch directory for the job on the node's local disk, owned by the job user, before the job starts.
- [Check GPU health before each job](/slurm-lua/prolog-check-gpu-health/) Query nvidia-smi before a GPU job starts and drain the node if a GPU has fallen off the bus or reports uncorrected ECC errors, so the job is requeued elsewhere instead of failing.
- [Verify required filesystems before each job](/slurm-lua/prolog-check-mounts/) Check that the shared filesystems a job needs are mounted on the node before it starts.
- [Drop the page cache before each job](/slurm-lua/prolog-drop-caches/) Flush the page cache, dentries and inodes before a job starts on a whole-node allocation, so timings do not depend on what the previous job left in memory.
- [Check available memory before each job](/slurm-lua/prolog-check-free-memory/) Compare MemAvailable with a floor before starting a job.
- [Refuse to start on nodes with stray user processes](/slurm-lua/prolog-check-foreign-processes/) Before an exclusive job starts, look for processes owned by ordinary users other than the job owner.
- [Set the CPU governor to performance for each job](/slurm-lua/prolog-set-cpu-governor/) Switch the CPU frequency governor to performance when a job starts on a node, for clusters that let idle nodes drop to powersave.
- [Put a job's GPUs in exclusive-process mode](/slurm-lua/prolog-gpu-exclusive-process-mode/) Set the compute mode of the GPUs allocated to the job to EXCLUSIVE_PROCESS, so a second process cannot silently share a GPU and halve everyone's throughput.
- [Log job starts on the compute node](/slurm-lua/prolog-log-job-start/) Write a syslog line on the node when a job starts there, with user, job id and allocated GPUs.
- [Check local disk space before each job](/slurm-lua/prolog-check-local-disk/) Make sure the node's local scratch filesystem has free space before a job starts, and drain the node if it is nearly full.
- [Check clock synchronization before each job](/slurm-lua/prolog-check-time-sync/) Verify with chronyc that the node's clock is synchronized before running a job.
- [Check the InfiniBand link before each job](/slurm-lua/prolog-check-ib-link/) Confirm the node's InfiniBand port is Active and at the expected rate before a job starts.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
