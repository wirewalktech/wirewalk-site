---
layout: resource
title: "Slurm: Partition routing"
seo_title: "Slurm partition routing: 21 scripts"
description: "Pick, restrict and rewrite partitions based on what a job asks for. 21 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/partitions/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Pick, restrict and rewrite partitions based on what a job asks for."
no_contact: true
---
21 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Route jobs to a partition by time limit](/slurm-lua/route-by-time-limit/) Choose a partition from the time limit when the user named none: short jobs to the debug partition, long ones to the long partition, the rest to the default.
- [Route large-memory jobs to the bigmem partition](/slurm-lua/route-bigmem-by-memory/) Move a job to the large-memory partition when its per-node memory request is more than a standard node has and the user named no partition.
- [Route jobs to a partition by node count](/slurm-lua/route-by-node-count/) Send wide jobs to the partition built for them and everything else to the general partition, when the submission names no partition.
- [Reject unknown or inaccessible partition names](/slurm-lua/reject-unknown-partition/) Reject a partition name the user cannot use and list the ones they can.
- [Add an overflow partition to every request](/slurm-lua/add-overflow-partition/) Append a second partition to single-partition requests so the job starts in whichever has room first.
- [Reject jobs that list several partitions](/slurm-lua/reject-multi-partition/) Refuse -p with a comma-separated list.
- [Limit how many partitions a job may list](/slurm-lua/cap-partition-list-length/) Allow multi-partition submissions but cap the number of partitions.
- [Rewrite retired partition names to new ones](/slurm-lua/alias-retired-partitions/) Map old partition names onto their replacements at submit time, with a notice.
- [Choose the default partition from the account](/slurm-lua/default-partition-by-account/) When no partition is named, pick one from the charge account.
- [Choose the default partition from the submit host](/slurm-lua/default-partition-by-submit-host/) Pick the default partition from the login node the job was submitted on, for sites with separate login nodes per cluster section or architecture.
- [Warn when a job targets a partition that is down](/slurm-lua/warn-partition-down/) Tell the user at submit time that the partition they chose is not currently starting jobs, so they are not left wondering why nothing runs.
- [Route single-core jobs to a serial partition](/slurm-lua/route-serial-jobs/) Send one-task, one-CPU, one-node jobs to a partition of shared nodes when the user names none, keeping them from nibbling at nodes reserved for parallel work.
- [Route job arrays to a high-throughput partition](/slurm-lua/route-array-jobs/) Send job arrays to a partition tuned for many small jobs when the user picked none, so thousands of array tasks do not slow scheduling for everyone else.
- [Keep the debug partition for small test jobs](/slurm-lua/debug-partition-guard/) Reject arrays, large task counts and held-open jobs in the debug partition so it stays free for the quick tests it exists for.
- [Route --exclusive jobs to the whole-node partition](/slurm-lua/route-exclusive-jobs/) Move jobs that ask for --exclusive and name no partition to the partition that allocates whole nodes, instead of letting them empty out shared nodes.
- [Pick the first partition whose MaxTime fits the job](/slurm-lua/pick-partition-by-walltime-fit/) Walk an ordered list of partitions and choose the first one whose MaxTime covers the requested time limit, using the live partition settings instead of a copy in the script.
- [Require every job to name a partition](/slurm-lua/require-explicit-partition/) Reject jobs that rely on the default partition.
- [Add a preemptible partition to requeueable jobs](/slurm-lua/add-scavenger-partition/) Append the preemptible scavenger partition to jobs that allow requeue, so they can start early on idle owner nodes.
- [Lowercase partition names in submissions](/slurm-lua/normalize-partition-case/) Convert the partition name to lower case before Slurm looks it up.
- [Choose the partition from the requested QOS](/slurm-lua/route-by-qos/) Set the partition from the QOS when only a QOS was given.
- [Block certain accounts from certain partitions](/slurm-lua/block-account-in-partition/) Keep listed accounts out of listed partitions with a clear message, for cases where AllowAccounts would need every other account spelled out.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
