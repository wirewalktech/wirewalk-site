---
layout: resource
title: "Slurm: Epilog programs"
seo_title: "Slurm epilog programs: 13 scripts"
description: "Lua programs that clean up a node after a job ends. 13 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/epilog/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Lua programs that clean up a node after a job ends."
no_contact: true
---
13 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Remove the per-job scratch directory in the Epilog](/slurm-lua/epilog-remove-job-scratch/) Delete the job's private directory on node-local scratch when the job ends.
- [Kill leftover processes when a user's last job ends](/slurm-lua/epilog-kill-user-processes/) When a job ends, kill any processes the user still has on the node, but only if they have no other job running there.
- [Remove a user's files from /tmp after their last job](/slurm-lua/epilog-clean-tmp/) Delete files owned by the job user from /tmp and /var/tmp once they have no other job on the node.
- [Clear a user's /dev/shm files after their last job](/slurm-lua/epilog-clean-dev-shm/) Remove the user's files from /dev/shm when their last job on the node ends.
- [Remove leftover SysV IPC objects after a job](/slurm-lua/epilog-clean-sysv-ipc/) Delete System V shared memory segments and semaphores still owned by the user after their last job on the node.
- [Drop the page cache after each exclusive job](/slurm-lua/epilog-drop-caches/) Flush the page cache after a whole-node job ends, so the next job starts with memory and NUMA balance in a known state.
- [Find GPU processes left behind after a job](/slurm-lua/epilog-gpu-leftover-check/) After a GPU job ends, check that nothing is still running on its GPUs.
- [Record kernel OOM kills that happened during a job](/slurm-lua/epilog-log-oom-kills/) Scan the kernel log for out-of-memory kills since the job started and write them to syslog with the job id, so support can tell a user exactly which process was killed.
- [Log job ends on the compute node](/slurm-lua/epilog-log-job-end/) Write a syslog line on the node when a job ends there.
- [Reset GPU compute mode and power limits after a job](/slurm-lua/epilog-reset-gpu-settings/) Return the job's GPUs to default compute mode and clear any application clock settings when the job ends, undoing what a Prolog or the user changed.
- [Unmount FUSE filesystems a job left behind](/slurm-lua/epilog-unmount-fuse/) Lazily unmount FUSE mounts owned by the job user, such as sshfs or container overlays, when their last job on the node ends.
- [Drain the node if local disk is full after a job](/slurm-lua/epilog-drain-on-full-disk/) Check local scratch after each job and drain the node when it is nearly full, so the next job is not started on a node that cannot write temporary files.
- [Return the CPU governor to powersave after a job](/slurm-lua/epilog-restore-cpu-governor/) Switch the CPU governor back to an energy-saving setting when the last job leaves the node.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
