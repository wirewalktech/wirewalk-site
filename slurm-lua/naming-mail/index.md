---
layout: resource
title: "Slurm: Job names, comments and mail"
seo_title: "Slurm job names, comments and mail: 17 scripts"
description: "Normalize job names and comments and control who gets mailed and when. 17 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/naming-mail/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Normalize job names and comments and control who gets mailed and when."
no_contact: true
---
17 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Require a meaningful job name](/slurm-lua/require-job-name/) Reject jobs with no name or with a throwaway name, so squeue and accounting reports show something a human can recognize.
- [Cap the length of job names](/slurm-lua/cap-job-name-length/) Reject job names longer than a limit.
- [Replace awkward characters in job names](/slurm-lua/sanitize-job-name/) Replace spaces, quotes and shell metacharacters in job names with underscores, so names are safe in file patterns (%x), CSV exports and monitoring queries.
- [Prefix job names with the account](/slurm-lua/prefix-job-name-with-account/) Prepend the charge account to each job name unless it is already there, so a plain squeue listing shows at a glance whose project each job belongs to.
- [Turn off email for large job arrays](/slurm-lua/strip-mail-for-large-arrays/) Clear mail notifications on arrays above a size threshold.
- [Allow job email only to approved domains](/slurm-lua/restrict-mail-domains/) Reject --mail-user addresses outside the organization's domains, so the cluster cannot be used to send mail to arbitrary external addresses.
- [Complete bare user names in --mail-user](/slurm-lua/default-mail-domain/) Append the site mail domain to --mail-user values that have no @, so notifications reach a real mailbox instead of bouncing off the controller's local MTA.
- [Send mail on failure when an address is given](/slurm-lua/default-mail-on-failure/) Turn on failure notifications for jobs that set --mail-user but no --mail-type.
- [Disable job email notifications](/slurm-lua/disable-job-mail/) Clear --mail-type on every submission for clusters with no outbound mail.
- [Validate --mail-user address syntax](/slurm-lua/validate-mail-address/) Reject --mail-user values that are not plausible addresses, catching trailing commas, spaces and shell variables before they generate bounces.
- [Limit the number of --mail-user recipients](/slurm-lua/cap-mail-recipients/) Cap how many addresses a job may notify.
- [Skip start notifications for short jobs](/slurm-lua/drop-begin-mail-for-short-jobs/) Remove the BEGIN notification from jobs shorter than a few minutes.
- [Require a --comment on every job](/slurm-lua/require-comment/) Reject jobs without a comment on clusters that use the comment field for a grant number or work description in usage reports.
- [Cap the length of job comments](/slurm-lua/cap-comment-length/) Truncate over-long --comment values.
- [Require a ticket number for restricted partitions](/slurm-lua/require-ticket-in-comment/) Accept jobs in selected partitions only when the comment carries a ticket reference, tying each use of scarce hardware to an approved request.
- [Allow job email only to the submitting user](/slurm-lua/block-mail-to-other-users/) Reject --mail-user values that name anyone but the submitter.
- [Remove time-limit percentage notifications](/slurm-lua/strip-time-percent-mails/) Drop the TIME_LIMIT_50, 80 and 90 notifications while keeping begin, end and fail.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
