---
layout: resource
title: "Slurm: cli_filter client-side defaults"
seo_title: "Slurm cli_filter client-side defaults: 16 scripts"
description: "Set defaults inside sbatch, salloc and srun before the request is sent. 16 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/cli-defaults/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Set defaults inside sbatch, salloc and srun before the request is sent."
no_contact: true
---
16 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Default --hint=nomultithread in the Slurm client](/slurm-lua/cli-default-hint-nomultithread/) Set --hint=nomultithread as the client default so tasks get whole physical cores unless the user passes a different --hint.
- [Default --time in the Slurm client](/slurm-lua/cli-default-time/) Give every submission a short default time limit on the client side.
- [Default --mem-per-cpu in the Slurm client](/slurm-lua/cli-default-mem-per-cpu/) Set a default memory per CPU in sbatch, salloc and srun, visible to the user with -v, instead of relying on DefMemPerCPU in slurm.conf.
- [Take the default partition from an environment variable](/slurm-lua/cli-default-partition-from-env/) Use a site environment variable as the default partition, so login nodes or module files can steer users to different partitions without editing slurm.conf.
- [Read the default account from a per-user file](/slurm-lua/cli-default-account-from-file/) Set the default account from a one-line file in the user's home directory, letting people switch their default project without asking an administrator to change the association.
- [Default sbatch output file name pattern](/slurm-lua/cli-default-output-pattern/) Change the default sbatch output name from slurm-%j.out to a pattern that includes the job name, so a directory of logs is readable at a glance.
- [Default --gres-flags=enforce-binding in the client](/slurm-lua/cli-default-gres-flags/) Make enforce-binding the client default so GPU jobs get CPUs on the same socket as their GPUs unless the user explicitly asks for disable-binding.
- [Default srun CPU binding to cores](/slurm-lua/cli-default-cpu-bind/) Set --cpu-bind=cores as the srun default, for clusters whose TaskPluginParam leaves binding off and whose users then wonder why MPI ranks wander between cores.
- [Default srun --mpi plugin](/slurm-lua/cli-default-mpi-type/) Set the default --mpi type for srun on the client, for example pmix, so users of several MPI stacks do not each need MpiDefault to match their library.
- [Send batch jobs a signal before the time limit](/slurm-lua/cli-default-signal-before-timeout/) Default sbatch to --signal=B:USR1@120 so the batch shell gets SIGUSR1 two minutes before the time limit.
- [Default srun --kill-on-bad-exit](/slurm-lua/cli-default-kill-on-bad-exit/) Make srun terminate the whole step as soon as any task exits non-zero.
- [Default --threads-per-core=1 in the client](/slurm-lua/cli-default-threads-per-core/) Default every request to one thread per core on hyperthreaded clusters.
- [Default task distribution for srun](/slurm-lua/cli-default-distribution/) Set a default --distribution for srun so ranks are laid out block-wise across nodes and cyclically across sockets, which suits most MPI codes better than the built-in default.
- [Default srun memory binding to local](/slurm-lua/cli-default-mem-bind/) Default --mem-bind=local for srun so each task allocates memory on its own NUMA node, avoiding slow remote-node memory access on multi-socket machines.
- [Short default time for salloc and srun](/slurm-lua/cli-default-interactive-time/) Give interactive commands a short default time limit while leaving sbatch to the partition default.
- [Default QOS from the login host name](/slurm-lua/cli-default-qos-by-login-host/) Pick the default QOS from the host the command runs on, for sites where teaching and research users log in to different nodes.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
