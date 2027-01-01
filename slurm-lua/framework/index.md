---
layout: resource
title: "Slurm: Running several rules together"
seo_title: "Slurm running several rules together: 2 scripts"
description: "Loader and skeleton scripts for combining single-purpose rules into one job_submit.lua. 2 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/framework/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Loader and skeleton scripts for combining single-purpose rules into one job_submit.lua."
no_contact: true
---
2 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Run several job_submit.lua rule files in order](/slurm-lua/job-submit-chain/) Slurm loads exactly one job_submit.lua.
- [A commented job_submit.lua starting template](/slurm-lua/job-submit-skeleton/) A minimal job_submit.lua with both required functions, the usual helper for rejecting with a message, and comments on the things that trip people up: unset values, modify semantics and logging.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
