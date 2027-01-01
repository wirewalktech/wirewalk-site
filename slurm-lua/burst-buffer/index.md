---
layout: resource
title: "Slurm: Burst buffer plugin scripts"
seo_title: "Slurm burst buffer plugin scripts: 7 scripts"
description: "burst_buffer/lua scripts for staging data, per-job scratch and custom directives. 7 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/burst-buffer/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "burst_buffer/lua scripts for staging data, per-job scratch and custom directives."
no_contact: true
---
7 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Per-job directory on a fast shared filesystem](/slurm-lua/bb-per-job-scratch/) Create a private directory for each job on a fast shared filesystem when the job asks for it with a #BB_LUA line, export its path to the job, and remove it when the job is torn down.
- [Validate #BB_LUA directives at submit time](/slurm-lua/bb-validate-directives/) Check the burst buffer lines in a job script when it is submitted and reject unknown verbs or missing arguments with a readable message, before the job ever queues.
- [Stage input data in before a job starts](/slurm-lua/bb-stage-in-copy/) Copy input data named in '#BB_LUA stage_in SRC DST' lines to fast storage before the job starts.
- [Stage results out after a job ends](/slurm-lua/bb-stage-out-copy/) Copy results from fast storage back to project space after the job finishes, driven by '#BB_LUA stage_out SRC DST' lines.
- [Report burst buffer pool size from df](/slurm-lua/bb-pools-from-df/) Build the pool description Slurm asks for from the real free space of the fast filesystem, instead of a hard-coded number that drifts away from reality.
- [Answer scontrol show bbstat with usage per job](/slurm-lua/bb-status-report/) Implement the status hook so that 'scontrol show bbstat' prints the size of each job's directory on the fast tier.
- [Log every burst buffer stage with its arguments](/slurm-lua/bb-log-all-stages/) A skeleton burst_buffer.lua that implements every required function, logs each call with its arguments and returns success.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
