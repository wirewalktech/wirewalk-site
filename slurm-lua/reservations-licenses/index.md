---
layout: resource
title: "Slurm: Reservations and licenses"
seo_title: "Slurm reservations and licenses: 12 scripts"
description: "Steer jobs into reservations and make license requests explicit. 12 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/reservations-licenses/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Steer jobs into reservations and make license requests explicit."
no_contact: true
---
12 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Reject jobs naming a reservation that does not exist](/slurm-lua/validate-reservation-exists/) Look the reservation name up in the controller's list and reject unknown names with the list of current ones.
- [Put users into their reservation automatically](/slurm-lua/auto-join-user-reservation/) When a running reservation lists the submitting user and the job names none, attach the job to it.
- [Warn when a job is longer than its reservation](/slurm-lua/warn-job-outlasts-reservation/) Tell the user when the job's time limit runs past the end of the reservation it names.
- [Set the partition from the reservation](/slurm-lua/partition-from-reservation/) When a job names a reservation but no partition, use the reservation's own partition.
- [Warn when a job overlaps a maintenance reservation](/slurm-lua/warn-upcoming-maintenance/) Compare the job's time limit with the start of the next maintenance reservation and tell the user when it cannot finish in time, along with the longest limit that would still fit.
- [Require a license request for licensed software](/slurm-lua/require-license-for-application/) Reject batch scripts that run a licensed application without a matching --licenses request, so Slurm can hold the job until a seat is free instead of letting it fail at start.
- [Reject unknown license names](/slurm-lua/validate-license-names/) Check --licenses against the names configured on the cluster and list the valid ones on a mismatch.
- [Cap licenses requested per job](/slurm-lua/cap-license-count/) Limit how many seats of any one license a single job may take, so one submission cannot hold the site's whole pool.
- [Add a filesystem license to every job](/slurm-lua/add-filesystem-license/) Attach a pseudo-license for the scratch filesystem to every job.
- [Add a filesystem license based on the work directory](/slurm-lua/filesystem-license-from-workdir/) Attach a pseudo-license for whichever filesystem the job runs from.
- [Keep job arrays out of course reservations](/slurm-lua/block-reservation-for-batch-arrays/) Reject job arrays submitted into training reservations.
- [Cap job size inside shared reservations](/slurm-lua/cap-job-size-in-reservation/) Limit CPUs and time for jobs in reservations shared by a group, such as a workshop, so every participant gets a turn.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
