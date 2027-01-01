---
layout: resource
title: "Slurm: Logging and audit"
seo_title: "Slurm logging and audit: 12 scripts"
description: "Record what was submitted and what the plugin changed. 12 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/audit/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Record what was submitted and what the plugin changed."
no_contact: true
---
12 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Log one line per job submission](/slurm-lua/log-every-submission/) Write a compact line to the slurmctld log for every submission: user, account, partition, size and time limit.
- [Log who changes which job fields](/slurm-lua/log-job-modifications/) Log every scontrol update that touches a job's time limit, partition, QOS, priority or nice, with the old and new values and the uid that made the change.
- [Record the submit host in the admin comment](/slurm-lua/tag-admin-comment-submit-host/) Store the submitting host and working directory in the job's admin comment, which is kept in accounting and cannot be edited by users.
- [Log a checksum of each batch script](/slurm-lua/log-script-checksum/) Compute a simple checksum of the batch script and log it with the job owner.
- [Log every GPU request](/slurm-lua/log-gpu-requests/) Write a log line for each job that requests GPUs, with the model, count, account and time limit.
- [Keep the original request in the admin comment](/slurm-lua/record-original-request/) Save the time limit, partition and QOS the user actually asked for in the admin comment before other rules rewrite them.
- [Append submissions to a JSON lines file](/slurm-lua/log-submissions-to-jsonl/) Append one JSON object per submission to a local file for ingestion by a log shipper.
- [Log unusually large job requests](/slurm-lua/log-large-requests/) Log a warning line whenever a submission exceeds CPU, node or GPU thresholds, so operators see big requests arrive without watching the queue.
- [Count submissions per user and log totals](/slurm-lua/submission-counters/) Keep an in-memory count of submissions per user and write the totals to the log every so many submissions.
- [Dump the job request to the log for debugging](/slurm-lua/debug-dump-job-desc/) Log the commonly used job_desc fields for submissions from selected users.
- [Stamp the policy version on every job](/slurm-lua/stamp-policy-version/) Append the version of your job_submit policy to each job's admin comment.
- [Log interactive session requests](/slurm-lua/log-interactive-sessions/) Log each salloc or srun allocation request with its size and time limit, giving a record of interactive demand that batch-oriented reports usually miss.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
