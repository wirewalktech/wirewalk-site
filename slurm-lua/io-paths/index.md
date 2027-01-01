---
layout: resource
title: "Slurm: Output paths and working directories"
seo_title: "Slurm output paths and working directories: 15 scripts"
description: "Keep job output and working directories on the right filesystems. 15 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/io-paths/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Keep job output and working directories on the right filesystems."
no_contact: true
---
15 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Block job output on forbidden filesystems](/slurm-lua/block-output-prefixes/) Reject jobs whose stdout or stderr path sits under a forbidden prefix such as /tmp, /dev/shm or a read-only software tree, where the job would fail or fill node memory.
- [Block jobs started from forbidden directories](/slurm-lua/block-workdir-prefixes/) Reject jobs whose working directory is under a path that compute nodes do not share or must not write to, such as /tmp or /root on the login node.
- [Require jobs to run from scratch or project space](/slurm-lua/require-workdir-on-scratch/) Accept only jobs whose working directory is on one of the filesystems meant for job I/O.
- [Warn when output file names lack the job id](/slurm-lua/warn-output-without-jobid/) Remind users who set --output without %j that every run will overwrite the same file, which loses the log of the run they later need to debug.
- [Require %a in array job output names](/slurm-lua/require-array-index-in-output/) Reject array jobs whose --output pattern has neither %a nor %j.
- [Cap the length of output file paths](/slurm-lua/cap-output-path-length/) Reject stdout and stderr paths longer than the filesystem allows once patterns are expanded, so the job does not fail at start with a path-too-long error.
- [Reject working directories with spaces](/slurm-lua/reject-spaces-in-paths/) Reject jobs whose working directory or output path contains spaces.
- [Warn when a job runs from the home directory](/slurm-lua/warn-workdir-in-home/) Accept the job but tell the user that home directories are small and slow, and point them at scratch.
- [Block jobs started from another user's home](/slurm-lua/block-workdir-in-others-home/) Reject jobs whose working directory is inside a different user's home directory.
- [Reject ~ in output paths](/slurm-lua/reject-tilde-in-output-path/) Reject --output and --error values starting with ~.
- [Reject shell variables in #SBATCH output paths](/slurm-lua/reject-shell-variables-in-output-path/) Reject output paths containing a dollar sign.
- [Warn about unknown % patterns in output names](/slurm-lua/warn-unknown-filename-patterns/) Flag percent codes in --output and --error that Slurm does not define.
- [Warn when job output goes to node-local disk](/slurm-lua/warn-output-on-node-local-disk/) Tell the user when stdout is written under a node-local path.
- [Block job I/O paths under system directories](/slurm-lua/block-output-under-system-dirs/) Reject working directories and output paths under system locations such as /etc, /usr or /boot.
- [Keep array stderr in per-task files](/slurm-lua/require-stderr-separate-for-arrays/) Reject array jobs that set --error without a task index pattern while stdout has one.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
