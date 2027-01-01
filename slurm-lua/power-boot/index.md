---
layout: resource
title: "Slurm: Power saving, reboot and node features"
seo_title: "Slurm power saving, reboot and node features: 5 scripts"
description: "ResumeProgram, SuspendProgram, RebootProgram and node feature helpers. 5 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/power-boot/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "ResumeProgram, SuspendProgram, RebootProgram and node feature helpers."
no_contact: true
---
5 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

## Slurm ResumeProgram in Lua

- [ResumeProgram: power nodes on with IPMI](/slurm-lua/resumeprogram-ipmi-power-on/) Expand the hostlist Slurm passes in and power each node on through its BMC.

## Slurm SuspendProgram in Lua

- [SuspendProgram: power idle nodes off with IPMI](/slurm-lua/suspendprogram-ipmi-power-off/) Power down the nodes Slurm hands over for suspension, skipping any that are on a keep-alive list or still have someone logged in.

## Slurm RebootProgram in Lua

- [RebootProgram: reboot a node cleanly](/slurm-lua/rebootprogram-safe-reboot/) Reboot a node on scontrol reboot after syncing disks and logging who asked.

## Slurm node_features/helpers script in Lua

- [node_features/helpers script: switch SMT on or off](/slurm-lua/node-features-helper-smt/) A helper for the node_features/helpers plugin that reports whether SMT is active and switches it when a job asks for the other setting with --constraint=smt_on or smt_off.

## Slurm UnkillableStepProgram in Lua

- [UnkillableStepProgram: capture why a step would not die](/slurm-lua/unkillablestepprogram-collect-evidence/) When slurmd gives up killing a step, save the process table and stack state of the stuck processes to a file before the node is drained.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
