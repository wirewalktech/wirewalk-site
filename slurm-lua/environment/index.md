---
layout: resource
title: "Slurm: Job environment"
seo_title: "Slurm job environment: 11 scripts"
description: "Read and set batch job environment variables at submission. 11 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/environment/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Read and set batch job environment variables at submission."
no_contact: true
---
11 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Reject batch jobs submitted with LD_PRELOAD set](/slurm-lua/block-ld-preload/) Reject sbatch submissions whose environment carries LD_PRELOAD.
- [Set OMP_NUM_THREADS from --cpus-per-task](/slurm-lua/default-omp-num-threads/) Set OMP_NUM_THREADS in the batch environment to the job's CPUs per task when the user has not set it.
- [Warn when a job is submitted from conda base](/slurm-lua/warn-conda-base-env/) Tell users who submit with the conda base environment active that it will be inherited by the job, which commonly shadows site MPI and compiler modules.
- [Add site variables to every batch job](/slurm-lua/inject-site-environment/) Add a fixed set of site variables, such as the cluster name and scratch root, to the environment of every batch job so portable scripts can rely on them.
- [Warn about very large submission environments](/slurm-lua/warn-huge-environment/) Flag batch jobs submitted with an unusually large environment.
- [Warn when deprecated modules are loaded at submit](/slurm-lua/warn-deprecated-modules/) Check the modules loaded in the submitting shell against a list of deprecated ones and tell the user what to move to, before the old module is removed.
- [Warn about credentials in the submission environment](/slurm-lua/warn-secrets-in-environment/) Warn when well-known credential variables are present in the environment of a batch job.
- [Set PYTHONUNBUFFERED for batch jobs](/slurm-lua/default-python-unbuffered/) Set PYTHONUNBUFFERED=1 in batch environments that do not define it, so Python output reaches the job log as it is printed instead of when the buffer fills or the job dies.
- [Warn when HOME does not match the submitting user](/slurm-lua/warn-home-mismatch/) Flag batch jobs whose HOME variable points at another user's home directory, the usual sign of a submission made through su or sudo without a clean environment.
- [Point the Apptainer cache at scratch](/slurm-lua/default-apptainer-cache-dir/) Set APPTAINER_CACHEDIR for batch jobs that do not define it, so container layers are cached on scratch instead of filling the user's home quota.
- [Cap BLAS and MKL threads to the job's CPUs](/slurm-lua/set-thread-library-limits/) Set MKL_NUM_THREADS, OPENBLAS_NUM_THREADS and NUMEXPR_NUM_THREADS to the CPUs per task when they are unset.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
