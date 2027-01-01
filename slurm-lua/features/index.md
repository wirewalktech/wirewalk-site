---
layout: resource
title: "Slurm: Constraints, features and node selection"
seo_title: "Slurm constraints, features and node selection: 17 scripts"
description: "Add, require and validate node features, node lists and placement flags. 17 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/features/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Add, require and validate node features, node lists and placement flags."
no_contact: true
---
17 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Add a default node feature per partition](/slurm-lua/default-feature-by-partition/) AND a feature onto every job in a partition that gave no constraint of its own, for example to keep jobs on the current CPU generation unless they ask for something else.
- [Reject unknown node feature names](/slurm-lua/validate-feature-names/) Check every name in --constraint against the list of features defined on the cluster and reject typos, which would otherwise leave the job pending forever.
- [Pin jobs to the default CPU architecture](/slurm-lua/default-cpu-architecture/) On clusters with both x86_64 and aarch64 nodes, add the default architecture feature to jobs that name neither, so binaries do not land on the wrong instruction set.
- [Reject complex --constraint expressions](/slurm-lua/reject-complex-constraints/) Allow simple AND lists in --constraint and reject OR, counts and bracket syntax, which are expensive to schedule and easy to get subtly wrong.
- [Require InfiniBand nodes for multi-node jobs](/slurm-lua/add-ib-feature-for-multinode/) Add the InfiniBand feature to multi-node jobs so MPI work never lands on Ethernet-only nodes in a mixed partition.
- [Block --nodelist for ordinary users](/slurm-lua/block-nodelist-requests/) Reject --nodelist from non-administrators.
- [Limit how many nodes a job may exclude](/slurm-lua/cap-excluded-nodes/) Reject --exclude lists that name more than a few nodes or use wide ranges.
- [Cap --switches count and wait time](/slurm-lua/cap-switch-wait/) Limit how long a job may hold out for a tight switch layout.
- [Prefer newer nodes with a soft constraint](/slurm-lua/prefer-newer-nodes/) Set --prefer to the newest node generation for jobs that did not set it.
- [Reject features that do not exist in the partition](/slurm-lua/feature-partition-conflicts/) Check requested features against a table of which features each partition has and reject impossible pairs such as an a100 constraint in the CPU partition.
- [Translate old feature names to current ones](/slurm-lua/translate-feature-aliases/) Rewrite retired feature names in --constraint to their replacements, so scripts written for the previous hardware generation keep working after a refresh.
- [Make wide jobs exclusive automatically](/slurm-lua/exclusive-for-wide-jobs/) Set --exclusive on jobs at or above a node count.
- [Reject --exclusive on small jobs](/slurm-lua/block-exclusive-small-jobs/) Refuse --exclusive for jobs that ask for only a few CPUs.
- [Reject --oversubscribe requests](/slurm-lua/block-oversubscribe/) Refuse --oversubscribe.
- [Share nodes only between one user's jobs](/slurm-lua/default-exclusive-user/) Set --exclusive=user on every job that did not choose a sharing mode, so a node runs jobs from one user at a time.
- [Cap the size of --nodelist requests](/slurm-lua/cap-nodelist-length/) Allow --nodelist but limit how many nodes it may name, so benchmark runs on a specific node remain possible while hand-built 200-node lists do not.
- [Lowercase feature names in --constraint](/slurm-lua/lowercase-constraints/) Convert --constraint to lower case.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
