---
layout: resource
title: "Slurm: Walltime and time limits"
seo_title: "Slurm walltime and time limits: 20 scripts"
description: "Require, cap, default and shape job time limits so backfill scheduling has real numbers to work with. 20 Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/time-limits/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Require, cap, default and shape job time limits so backfill scheduling has real numbers to work with."
no_contact: true
---
20 scripts. Each page has the full source, its settings and install steps.

- [Require a time limit on every Slurm job](/slurm-lua/require-time-limit/) Reject jobs submitted without --time.
- [Cap Slurm job time limits cluster-wide](/slurm-lua/cap-time-limit/) Reject any job asking for more walltime than a single cluster-wide maximum, on submit and on scontrol update.
- [Lower oversized time limits instead of rejecting](/slurm-lua/clamp-time-limit/) Quietly reduce a time limit that is above the site maximum and tell the user what happened.
- [Set a default time limit per partition](/slurm-lua/default-time-limit-by-partition/) Fill in a short default time limit when the user gave none, using a table keyed by partition.
- [Reject jobs that ask for unlimited time](/slurm-lua/reject-unlimited-time/) Refuse --time=UNLIMITED (and --time=0, which means the same).
- [Round time limits up to a fixed step](/slurm-lua/round-time-limit-up/) Round each time limit up to the next multiple of a step such as 15 minutes.
- [Reject time limits above the partition MaxTime](/slurm-lua/time-limit-vs-partition-max/) Compare the request with the MaxTime of the partition it names and reject it straight away with a clear message.
- [Apply per-partition time caps from a table](/slurm-lua/cap-time-by-partition-table/) Enforce time caps that are tighter than the partitions' own MaxTime, from a table in the script.
- [Set --time-min so backfill can shrink jobs](/slurm-lua/set-time-min-for-backfill/) Give every job a minimum time equal to a fraction of its time limit when the user set none.
- [Reject --time-min larger than --time](/slurm-lua/reject-time-min-above-limit/) Catch a minimum time that is greater than the time limit.
- [Cap node-hours per Slurm job](/slurm-lua/cap-node-hours/) Limit nodes multiplied by walltime for a single job.
- [Cap core-hours per Slurm job](/slurm-lua/cap-core-hours/) Limit CPUs multiplied by walltime for one job.
- [Warn users about very long time limits](/slurm-lua/warn-long-time-limit/) Accept the job but print a reminder when the time limit is longer than a threshold.
- [Cap time limits by charge account](/slurm-lua/cap-time-by-account/) Apply different maximum time limits to different accounts, with a default for everyone else.
- [Require a time limit only on multi-node jobs](/slurm-lua/require-time-for-large-jobs/) Let small jobs fall back to the partition default but insist on an explicit --time once a job asks for more than a set number of nodes.
- [Limit how far ahead --begin can defer a job](/slurm-lua/limit-begin-time-horizon/) Reject jobs whose --begin time is further in the future than a set number of days.
- [Scale time limits on slower hardware partitions](/slurm-lua/scale-time-limit-slow-partition/) Multiply the requested time limit by a factor when the job goes to a partition of older, slower nodes, so a script tuned for the fast partition does not time out there.
- [Set a default time limit from the QOS](/slurm-lua/default-time-limit-by-qos/) Fill in a missing time limit from a table keyed by QOS name.
- [Raise very short time limits to a floor](/slurm-lua/min-time-limit-floor/) Bump time limits below a floor up to the floor.
- [Cap GPU-hours per Slurm job](/slurm-lua/cap-gpu-hours/) Limit GPUs multiplied by walltime for a single job.

## Other categories

[Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
