---
layout: resource
title: "Slurm: Memory requests"
seo_title: "Slurm memory requests: 18 scripts"
description: "Require, cap and default memory requests, and catch the common per-CPU versus per-node mistakes. 18 Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/memory/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Require, cap and default memory requests, and catch the common per-CPU versus per-node mistakes."
no_contact: true
---
18 scripts. Each page has the full source, its settings and install steps.

- [Require a memory request on every Slurm job](/slurm-lua/require-memory-request/) Reject jobs that give neither --mem nor --mem-per-cpu (nor --mem-per-gpu).
- [Cap memory per CPU on Slurm jobs](/slurm-lua/cap-mem-per-cpu/) Reject --mem-per-cpu values above what a core's share of node memory is.
- [Cap memory per node on Slurm jobs](/slurm-lua/cap-mem-per-node/) Reject --mem requests larger than the biggest node can supply.
- [Set a default memory per CPU](/slurm-lua/default-mem-per-cpu/) Give jobs with no memory request a per-CPU default and tell the user.
- [Set default memory per CPU by partition](/slurm-lua/default-mem-by-partition/) Apply a different default memory per CPU depending on the partition, for clusters where node types differ a lot in memory per core.
- [Raise CPUs per task to cover a large --mem-per-cpu](/slurm-lua/convert-mem-per-cpu-to-cpus/) When memory per CPU is above a core's share, raise cpus-per-task so the job is charged for the cores whose memory it takes, and lower memory per CPU to match.
- [Reject --mem=0 on shared partitions](/slurm-lua/reject-mem-zero/) Refuse --mem=0, which asks for all memory on every allocated node.
- [Raise tiny memory requests to a floor](/slurm-lua/min-memory-floor/) Lift memory requests below a floor up to the floor.
- [Cap total memory across all nodes of a job](/slurm-lua/cap-total-job-memory/) Limit memory per node multiplied by node count.
- [Warn when --mem is close to a whole node](/slurm-lua/warn-mem-near-node-size/) Tell the user when a per-node memory request is within a few percent of total node memory.
- [Cap per-node memory by charge account](/slurm-lua/cap-memory-by-account/) Apply a lower memory ceiling to selected accounts, such as trial or teaching accounts, while leaving research accounts at the hardware limit.
- [Reject memory above the partition MaxMemPerNode](/slurm-lua/reject-mem-over-partition-max/) Check --mem against the MaxMemPerNode of the requested partition and say which partition and which limit were hit, instead of leaving the job pending.
- [Require --mem only on shared partitions](/slurm-lua/require-mem-on-shared-partitions/) Insist on a memory request for partitions where nodes are shared, and skip the check on whole-node partitions where memory is implied by the node.
- [Round memory requests up to whole gigabytes](/slurm-lua/round-memory-to-gb/) Round per-node memory requests up to the next gigabyte.
- [Cap --tmp local disk requests](/slurm-lua/cap-tmp-disk-request/) Reject --tmp values larger than the local scratch any node has.
- [Set a default --tmp local disk request](/slurm-lua/default-tmp-disk/) Give every job a small default --tmp so the scheduler avoids nodes whose local disk is nearly full or missing.
- [Require --mem-per-gpu or --mem on GPU partitions](/slurm-lua/reject-mem-per-cpu-on-gpu-partition/) On GPU partitions, refuse --mem-per-cpu and ask for --mem or --mem-per-gpu.
- [Cap memory per task](/slurm-lua/cap-memory-per-task/) Limit memory per task (memory per CPU times CPUs per task).

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
