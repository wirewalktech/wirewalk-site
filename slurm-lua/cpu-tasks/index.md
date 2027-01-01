---
layout: resource
title: "Slurm: CPU, task and node counts"
seo_title: "Slurm cpu, task and node counts: 22 scripts"
description: "Validate and normalize core, task, thread and node requests before they reach the scheduler. 22 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/cpu-tasks/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Validate and normalize core, task, thread and node requests before they reach the scheduler."
no_contact: true
---
22 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Cap CPUs per task at the node core count](/slurm-lua/cap-cpus-per-task/) Reject --cpus-per-task values larger than the cores on the biggest node.
- [Cap total CPUs per Slurm job](/slurm-lua/cap-total-cpus/) Reject jobs whose task count times CPUs per task is above a per-job ceiling.
- [Cap the number of nodes per Slurm job](/slurm-lua/cap-node-count/) Reject jobs that ask for more nodes than a site-wide ceiling, checking the minimum node count on submit and on update.
- [Default jobs to one thread per core](/slurm-lua/default-no-hyperthreads/) Set threads-per-core to 1 when the user did not choose, so each task gets a physical core.
- [Reject node ranges such as -N 2-8](/slurm-lua/require-fixed-node-count/) Refuse jobs whose minimum and maximum node counts differ.
- [Reject jobs with fewer tasks than nodes](/slurm-lua/reject-fewer-tasks-than-nodes/) Catch -N larger than -n.
- [Keep multi-node jobs out of serial partitions](/slurm-lua/single-node-partition-guard/) Reject jobs asking for more than one node in partitions meant for single-node work, with a message that names the partition to use instead.
- [Require a task count on multi-node jobs](/slurm-lua/require-tasks-on-multi-node-jobs/) Reject multi-node jobs that set neither --ntasks nor --ntasks-per-node.
- [Cap --ntasks-per-node at the node core count](/slurm-lua/cap-ntasks-per-node/) Reject --ntasks-per-node above the core count of a node, taking CPUs per task into account, before the scheduler has to work out that no node fits.
- [Round CPUs per task up to whole cores](/slurm-lua/round-cpus-to-whole-cores/) On hyperthreaded nodes, round an odd --cpus-per-task up to the next even number so a task never shares a physical core with another job's thread.
- [Block user --cpu-freq requests](/slurm-lua/block-cpu-freq-requests/) Refuse --cpu-freq on submission.
- [Pack jobs onto the fewest nodes](/slurm-lua/prefer-min-node-count/) Set the --use-min-nodes flag on every job so that a request with a node range is placed on the smallest node count that satisfies it, leaving whole nodes free for larger work.
- [Remove --spread-job from submissions](/slurm-lua/block-spread-job/) Clear the --spread-job flag, which spreads a job over as many nodes as possible.
- [Keep small jobs out of the large-job partition](/slurm-lua/reject-small-jobs-in-large-partition/) Reject jobs below a minimum node count in a partition reserved for large runs, so that partition is not filled node by node with serial work.
- [Remove socket and core layout constraints](/slurm-lua/strip-socket-core-constraints/) Clear --sockets-per-node and --cores-per-socket from requests.
- [Reject --contiguous node requests](/slurm-lua/reject-contiguous/) Refuse --contiguous.
- [Block --core-spec and --thread-spec](/slurm-lua/block-core-spec/) Refuse user requests for specialized cores or threads.
- [Require whole-node CPU counts on exclusive partitions](/slurm-lua/require-whole-node-cpu-multiples/) On partitions that allocate whole nodes, reject task counts that are not a multiple of the node's core count, so users see what they will be charged for.
- [Cap the number of tasks per job](/slurm-lua/cap-task-count/) Reject jobs with more tasks than a set ceiling.
- [Warn about multi-node jobs with a single task](/slurm-lua/warn-one-task-many-nodes/) Accept but flag a job that asks for several nodes and exactly one task.
- [Cap --mincpus at the node core count](/slurm-lua/cap-mincpus-per-node/) Reject --mincpus values that no node can satisfy.
- [Cap CPUs per task by partition](/slurm-lua/cap-cpus-per-task-by-partition/) Apply a per-partition ceiling on --cpus-per-task from a table, for clusters whose partitions have different core counts per node.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
