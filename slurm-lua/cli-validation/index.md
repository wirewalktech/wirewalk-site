---
layout: resource
title: "Slurm: cli_filter client-side validation"
seo_title: "Slurm cli_filter client-side validation: 22 scripts"
description: "Catch mistakes in the user's terminal before the controller ever sees the job. 22 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/cli-validation/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Catch mistakes in the user's terminal before the controller ever sees the job."
no_contact: true
---
22 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Require --time in the Slurm client](/slurm-lua/cli-require-time/) Stop sbatch, salloc and srun in the user's terminal when no time limit was given, before the request reaches the controller.
- [Require --account in the Slurm client](/slurm-lua/cli-require-account/) Refuse to submit without -A, with the error printed by the client.
- [Block sbatch --wrap in the client](/slurm-lua/cli-block-wrap/) Reject sbatch --wrap at the command line, so one-liner jobs that leave no script behind never get submitted.
- [Require a partition when requesting GPUs](/slurm-lua/cli-require-partition-for-gpus/) Catch GPU requests that name no partition, in the client, and tell the user which partition has GPUs.
- [Block bare srun on login nodes](/slurm-lua/cli-block-srun-outside-allocation/) Reject srun when it is run outside an allocation, pointing the user to salloc or sbatch.
- [Block sbatch from inside a running job](/slurm-lua/cli-block-sbatch-inside-job/) Refuse sbatch when it is invoked from within a job, unless the user sets an override variable.
- [Refuse batch scripts stored in /tmp](/slurm-lua/cli-block-scripts-from-tmp/) Reject sbatch when the script path is under /tmp or another node-local directory.
- [Refuse to submit with LD_PRELOAD set](/slurm-lua/cli-block-ld-preload/) Stop submission in the client when LD_PRELOAD is set in the calling shell.
- [Limit job array size in the client](/slurm-lua/cli-limit-array-size/) Check --array in sbatch against a maximum range and fail fast with a clear message, without a round trip to the controller.
- [Block --nodelist in the client](/slurm-lua/cli-block-nodelist/) Reject -w/--nodelist in sbatch and salloc at the command line.
- [Require --job-name for sbatch](/slurm-lua/cli-require-job-name/) Make sbatch fail when no job name is given on the command line or in the script, so jobs are not all named after a generic run.sh.
- [Cap GPUs for salloc and srun in the client](/slurm-lua/cli-cap-interactive-gpus/) Limit interactive GPU requests in the client, with the message shown right at the prompt where the user typed the command.
- [Check partition names in the client](/slurm-lua/cli-validate-partition-names/) Compare -p against the list of partitions and suggest the closest match for a near miss, so a typo is corrected at the prompt.
- [Reject --x11 on sbatch](/slurm-lua/cli-block-x11-for-batch/) Reject X11 forwarding on batch jobs, where there is no display to forward to and the job fails at start with a cryptic message.
- [Refuse to submit jobs as root](/slurm-lua/cli-block-root/) Stop sbatch, salloc and srun when the calling user is root, unless an override variable is set.
- [Refuse sbatch from the top of the home directory](/slurm-lua/cli-block-submit-from-home/) Reject sbatch when the current directory is the user's home directory itself, which fills with hundreds of slurm-*.out files.
- [Cap task count for interactive commands](/slurm-lua/cli-cap-interactive-tasks/) Reject large --ntasks values on salloc and on srun outside an allocation, directing the user to sbatch for work of that size.
- [Reject --oversubscribe in the client](/slurm-lua/cli-block-oversubscribe/) Refuse -s/--oversubscribe at the command line, with an explanation, on clusters that do not allow jobs to share allocated cores.
- [Check --constraint feature names in the client](/slurm-lua/cli-validate-constraint-names/) Validate feature names in --constraint against the site's list while the user is still at the prompt, listing the valid names on a typo.
- [Reject --exclusive on interactive commands](/slurm-lua/cli-block-exclusive-interactive/) Refuse --exclusive for salloc and for srun outside a job, so interactive shells cannot hold whole nodes.
- [Require a memory option in the client](/slurm-lua/cli-require-mem/) Fail sbatch and salloc at the prompt when none of --mem, --mem-per-cpu or --mem-per-gpu is given.
- [Catch tiny --mem values missing a unit](/slurm-lua/cli-reject-mem-without-unit/) Reject --mem and --mem-per-cpu values that are small bare numbers, such as --mem=16.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
