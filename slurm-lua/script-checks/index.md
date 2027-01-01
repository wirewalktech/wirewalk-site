---
layout: resource
title: "Slurm: Batch script checks"
seo_title: "Slurm batch script checks: 22 scripts"
description: "Inspect the submitted batch script for mistakes and banned patterns. 22 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/script-checks/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Inspect the submitted batch script for mistakes and banned patterns."
no_contact: true
---
22 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Require a shebang line in batch scripts](/slurm-lua/require-shebang/) Reject batch scripts whose first line is not an interpreter line.
- [Reject batch scripts with Windows line endings](/slurm-lua/reject-crlf-scripts/) Reject scripts containing carriage returns.
- [Reject batch scripts with no commands](/slurm-lua/reject-empty-script/) Reject scripts that contain only comments and blank lines.
- [Warn about #SBATCH lines after the first command](/slurm-lua/warn-late-sbatch-directives/) Tell the user when #SBATCH lines appear below the first command.
- [Block batch scripts containing banned patterns](/slurm-lua/block-patterns-in-script/) Reject scripts that match any entry in a list of Lua patterns, each with its own explanation.
- [Suggest srun when a script calls mpirun](/slurm-lua/warn-mpirun-use-srun/) Print a hint when the script launches MPI with mpirun or mpiexec on a cluster where srun is the supported launcher with proper binding and accounting.
- [Cap the size of batch scripts](/slurm-lua/cap-script-size/) Reject very large batch scripts, which usually have data pasted into them.
- [Reject binaries submitted as batch scripts](/slurm-lua/reject-binary-script/) Reject a compiled executable passed to sbatch in place of a script.
- [Warn about mistyped #SBATCH directive lines](/slurm-lua/warn-malformed-sbatch-lines/) Spot lines that were clearly meant as directives but will be treated as comments, such as '# SBATCH', '#sbatch' or '#SBATCH--time', and tell the user which line to fix.
- [Reject scripts that only have #PBS directives](/slurm-lua/reject-pbs-only-scripts/) Reject scripts carrying #PBS directives and no #SBATCH ones.
- [Insert a site preamble into every batch script](/slurm-lua/inject-script-preamble/) Add a line right after the shebang that sources a site profile, so every batch job starts with the same module setup and environment regardless of the user's dotfiles.
- [Reject batch scripts that contain credentials](/slurm-lua/block-secrets-in-script/) Reject scripts with what look like hard-coded keys or passwords.
- [Allow only approved script interpreters](/slurm-lua/restrict-shebang-interpreters/) Accept batch scripts only when their shebang names an approved interpreter.
- [Warn when a multi-node script never calls srun](/slurm-lua/warn-no-launcher-in-multinode-script/) Flag multi-node batch jobs whose script contains no srun, mpirun or mpiexec.
- [Reject jobs that only sleep to hold resources](/slurm-lua/block-placeholder-jobs/) Reject batch scripts whose only real command is a long sleep or an endless loop.
- [Reject batch scripts that launch crypto miners](/slurm-lua/block-crypto-miners/) Reject scripts naming well-known mining programs or pool protocols, and log the attempt with the user name.
- [Block sbatch --wrap submissions](/slurm-lua/block-sbatch-wrap/) Reject jobs created with sbatch --wrap.
- [Warn about hard-coded /tmp paths in scripts](/slurm-lua/warn-hardcoded-tmp/) Point out scripts that write to /tmp directly on clusters where each job gets its own scratch directory in TMPDIR.
- [Flag batch scripts that resubmit themselves](/slurm-lua/warn-self-resubmitting-scripts/) Note in the controller log, and remind the user, when a script calls sbatch on itself.
- [Warn when scripts enable unlimited core dumps](/slurm-lua/warn-unlimited-core-dumps/) Tell users whose scripts run 'ulimit -c unlimited' where core files will land and how large they can be, before a 500-rank crash fills their quota.
- [Suggest error handling in multi-step scripts](/slurm-lua/suggest-set-e/) Hint at 'set -e' when a bash script runs several commands with no error handling at all.
- [Reject scripts that use login-node-only paths](/slurm-lua/block-login-node-paths/) Reject scripts that refer to paths existing only on login nodes, such as a local software tree, and name the equivalent path that compute nodes can see.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
