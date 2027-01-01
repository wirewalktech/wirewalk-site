---
layout: resource
title: "Slurm: Interactive jobs"
seo_title: "Slurm interactive jobs: 15 scripts"
description: "Separate salloc and srun sessions from batch work and keep them short and small. 15 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/interactive/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Separate salloc and srun sessions from batch work and keep them short and small."
no_contact: true
---
15 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Cap the time limit of interactive jobs](/slurm-lua/cap-interactive-time/) Limit salloc and srun sessions to a few hours.
- [Set a short default time for interactive jobs](/slurm-lua/default-interactive-time/) Give interactive sessions a short default time limit when none is set, instead of the partition default meant for batch jobs.
- [Cap CPUs for interactive jobs](/slurm-lua/cap-interactive-cpus/) Keep interactive sessions small by rejecting those that ask for more than a handful of CPUs.
- [Limit interactive jobs to one GPU](/slurm-lua/cap-interactive-gpus/) Allow interactive GPU sessions for debugging but cap them at a small GPU count, since an interactive shell keeps its GPUs allocated even while the user is reading documentation.
- [Route interactive jobs to an interactive partition](/slurm-lua/route-interactive-jobs/) Send salloc and srun sessions to the partition set aside for them when the user named none, so they start quickly and stay off production nodes.
- [Block interactive jobs in batch-only partitions](/slurm-lua/block-interactive-in-batch-partitions/) Reject salloc and srun allocations in partitions reserved for batch work and name the partition meant for interactive use.
- [Block batch jobs in the interactive partition](/slurm-lua/block-batch-in-interactive-partition/) Reject sbatch submissions to the interactive partition so it is not filled with batch work that makes people wait for a shell.
- [Put interactive jobs under an interactive QOS](/slurm-lua/interactive-qos/) Assign a dedicated QOS to interactive sessions that did not pick one.
- [Limit interactive jobs to one node](/slurm-lua/cap-interactive-nodes/) Reject interactive allocations spanning several nodes.
- [Boost the priority of interactive jobs](/slurm-lua/interactive-priority-boost/) Give interactive sessions a site factor bonus so a person waiting at a prompt gets nodes ahead of batch jobs that can wait.
- [Reject --exclusive on interactive jobs](/slurm-lua/block-interactive-exclusive/) Refuse --exclusive for salloc and srun sessions.
- [Require a time limit on interactive jobs](/slurm-lua/require-interactive-time/) Insist that interactive sessions state how long they need, even where batch jobs may use the partition default.
- [Cap memory for interactive jobs](/slurm-lua/cap-interactive-memory/) Limit per-node memory for interactive sessions so exploratory work cannot take a large-memory node away from the batch jobs queued for it.
- [Turn off requeue for interactive jobs](/slurm-lua/interactive-no-requeue/) Mark interactive allocations as not requeueable.
- [Block nested allocations from compute nodes](/slurm-lua/block-interactive-from-compute-nodes/) Reject interactive allocations requested from a compute node.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
