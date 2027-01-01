---
layout: resource
title: "Slurm: Containers, burst buffers and special flags"
seo_title: "Slurm containers, burst buffers and special flags: 13 scripts"
description: "Rules for containers, burst buffer directives, reboot, exclusive and other rarely used options. 13 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/special-flags/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Rules for containers, burst buffer directives, reboot, exclusive and other rarely used options."
no_contact: true
---
13 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Block --reboot for ordinary users](/slurm-lua/block-reboot-flag/) Reject --reboot from non-administrators.
- [Allow OCI container bundles only from approved paths](/slurm-lua/restrict-container-paths/) Accept --container only when the bundle path is under an approved directory.
- [Restrict burst buffer requests to approved accounts](/slurm-lua/block-burst-buffer-requests/) Reject burst buffer directives from accounts that have not been granted access to the fast storage tier.
- [Block --clusters on single-cluster sites](/slurm-lua/block-clusters-option/) Reject --clusters (-M).
- [Block --delay-boot requests](/slurm-lua/block-delay-boot/) Reject --delay-boot, which controls when nodes may be rebooted to satisfy a feature request, on clusters that do not use node feature reboots.
- [Block the --network option](/slurm-lua/block-network-option/) Reject --network, which passes options to the switch plugin.
- [Keep scrontab jobs small and short](/slurm-lua/restrict-scrontab-jobs/) Apply size and time limits to jobs created by scrontab.
- [Block heterogeneous jobs](/slurm-lua/block-het-jobs/) Reject heterogeneous job submissions on clusters that do not support them operationally, with a pointer to the usual alternative.
- [Make jobs non-requeueable unless asked](/slurm-lua/default-no-requeue/) Set --no-requeue on jobs that did not choose, on clusters where JobRequeue=1 is configured for the sake of a few workflows.
- [Block --immediate on batch partitions](/slurm-lua/block-immediate-option/) Reject --immediate outside the interactive partition.
- [Block user changes to accounting sample rates](/slurm-lua/block-acctg-freq/) Reject --acctg-freq.
- [Limit the number of heterogeneous job components](/slurm-lua/cap-het-job-components/) Allow heterogeneous jobs but cap how many components one may have.
- [Block user-supplied MCS labels](/slurm-lua/block-mcs-label/) Reject --mcs-label from users on clusters where multi-category security labels are assigned by the site, so a job cannot place itself in another group's isolation domain.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
