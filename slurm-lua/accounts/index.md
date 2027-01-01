---
layout: resource
title: "Slurm: Accounts, QOS and WCKeys"
seo_title: "Slurm accounts, qos and wckeys: 21 scripts"
description: "Enforce charge accounts, assign QOS and keep accounting fields clean. 21 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/accounts/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Enforce charge accounts, assign QOS and keep accounting fields clean."
no_contact: true
---
21 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Require an explicit account on every job](/slurm-lua/require-account/) Reject jobs submitted without -A.
- [Set the account from the primary group id](/slurm-lua/default-account-by-gid/) Fill in the account from a table of group ids when none was given, for sites whose accounts mirror Unix groups but whose users have no default association set.
- [Validate the format of account names](/slurm-lua/validate-account-format/) Reject account names that do not match the site's naming pattern before they reach accounting, with a message showing what a valid name looks like.
- [Reject jobs charged to expired accounts](/slurm-lua/reject-expired-accounts/) Refuse submissions against accounts whose end date has passed, from a table of dates in the script.
- [Require an explicit QOS on every job](/slurm-lua/require-qos/) Reject jobs submitted without --qos on clusters where the QOS decides priority and charging and there is no safe default.
- [Set the default QOS from the partition](/slurm-lua/default-qos-by-partition/) Assign a QOS based on the partition when the user gave none, so per-partition limits can live in QOS definitions without users having to type two options.
- [Assign a QOS from the job time limit](/slurm-lua/qos-by-time-limit/) Choose short, normal or long QOS from the time limit when no QOS was requested, so shorter jobs get the higher priority their QOS carries automatically.
- [Explain which QOS a user may request](/slurm-lua/explain-qos-not-allowed/) Reject a QOS that is not attached to the user's association and list the ones that are.
- [Reject jobs from associations marked suspended](/slurm-lua/block-suspended-associations/) Refuse submissions when the association's Comment field contains a keyword such as SUSPENDED.
- [Restrict a QOS to listed accounts](/slurm-lua/restrict-qos-to-accounts/) Allow selected QOS names only for particular accounts from a table in the script, as a quick override on top of what the accounting database grants.
- [Require a WCKey on every job](/slurm-lua/require-wckey/) Reject jobs without --wckey, for sites that use workload characterization keys to split usage by grant or work package inside one account.
- [Validate the format of WCKeys](/slurm-lua/validate-wckey-format/) Check --wckey against a naming pattern so free-text values do not pollute the accounting database with hundreds of one-off keys.
- [Default the WCKey to the account name](/slurm-lua/default-wckey-from-account/) Set the WCKey to the account name when none is given, so WCKey-based reports have no empty rows while users who need a finer key can still set one.
- [Lowercase account names in submissions](/slurm-lua/normalize-account-case/) Convert -A values to lower case.
- [Limit the size of jobs in a high-priority QOS](/slurm-lua/limit-high-priority-qos-size/) Accept the high-priority QOS only for jobs under a CPU and time ceiling, so the fast lane stays fast and cannot be used to jump the queue with large production runs.
- [Require a justification for the urgent QOS](/slurm-lua/require-comment-for-urgent-qos/) Accept the urgent QOS only when the job carries a --comment explaining why.
- [Derive the account from the project directory](/slurm-lua/account-from-workdir/) Set the account from the job's working directory when it sits under a project tree such as /projects/NAME, so jobs launched from a project's space are charged to that project.
- [Require the account to match the project directory](/slurm-lua/require-account-matches-workdir/) Reject jobs run from one project's directory but charged to another project.
- [Make jobs in the preemptible QOS requeueable](/slurm-lua/preemptible-qos-requires-requeue/) Turn on requeue for jobs in the preemptible QOS that did not choose.
- [Block user jobs charged to the root account](/slurm-lua/block-root-account/) Reject jobs from ordinary users that name the root account.
- [Pick the user's highest-priority QOS automatically](/slurm-lua/pick-highest-priority-qos/) When no QOS is requested, choose the one with the highest priority among those attached to the user's association, using the controller's own QOS priority values.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
