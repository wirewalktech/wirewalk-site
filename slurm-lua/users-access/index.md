---
layout: resource
title: "Slurm: User and group access"
seo_title: "Slurm user and group access: 13 scripts"
description: "Allow, deny and rate-limit submissions by user, host and group. 13 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/users-access/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Allow, deny and rate-limit submissions by user, host and group."
no_contact: true
---
13 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Reject submissions from users in a deny file](/slurm-lua/deny-user-list/) Refuse jobs from users listed in a local file.
- [Accept submissions only from an allow list](/slurm-lua/allow-user-list/) Accept jobs only from users named in a local file, for early-access periods and acceptance testing.
- [Accept jobs only from approved submit hosts](/slurm-lua/restrict-submit-hosts/) Reject submissions that do not come from a login node, matched by host name pattern.
- [Block jobs submitted as root](/slurm-lua/block-root-jobs/) Reject jobs that would run as root unless they come from a listed partition.
- [Block jobs from system accounts](/slurm-lua/block-system-uids/) Reject jobs from low-numbered system uids such as daemons and service accounts.
- [Rate-limit job submissions per user](/slurm-lua/rate-limit-submissions/) Limit each user to a number of submissions per time window, counted in the plugin's memory.
- [Cap pending and running jobs per user](/slurm-lua/cap-queued-jobs-per-user/) Reject a submission when the user already has more than a set number of jobs in the queue, counted from the controller's job table.
- [Require training before using a partition](/slurm-lua/require-training-for-partition/) Let only users listed in a file submit to selected partitions, for example after they have completed GPU onboarding.
- [Reject jobs from users over their storage quota](/slurm-lua/block-users-over-quota/) Refuse submissions from users named in an over-quota file that a nightly storage report writes.
- [Restrict partitions by primary group id](/slurm-lua/restrict-partition-to-gids/) Allow submissions to selected partitions only from users whose primary group is listed.
- [Confine guest users to one partition](/slurm-lua/confine-guest-accounts/) Force jobs from guest or workshop logins, recognized by user name pattern, into a single partition with small limits regardless of what they request.
- [Apply per-user CPU caps from a table](/slurm-lua/cap-cpus-for-listed-users/) Limit CPUs per job for individual users named in a table.
- [Block sbatch from inside running jobs](/slurm-lua/block-job-submission-from-jobs/) Reject batch submissions made from compute nodes.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
