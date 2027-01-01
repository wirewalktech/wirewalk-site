---
layout: resource
title: "Slurm: Maintenance windows and time-of-day rules"
seo_title: "Slurm maintenance windows and time-of-day rules: 11 scripts"
description: "Apply rules that depend on the clock: maintenance windows, nights and weekends. 11 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/maintenance/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Apply rules that depend on the clock: maintenance windows, nights and weekends."
no_contact: true
---
11 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Close the queue with a flag file](/slurm-lua/block-submissions-flag-file/) Reject all user submissions while a flag file exists, showing the file's contents as the reason.
- [Accept but hold jobs while a flag file exists](/slurm-lua/hold-submissions-flag-file/) While a flag file exists, accept submissions but place them on hold.
- [Defer jobs in a night partition until evening](/slurm-lua/defer-partition-to-night/) Set a start time of this evening on jobs submitted to the night partition during the day, so cheap off-peak work waits for the off-peak window without a separate reservation.
- [Start large jobs only outside working hours](/slurm-lua/defer-large-jobs-to-night/) Defer jobs above a CPU threshold to the evening when they are submitted during the working day, keeping daytime capacity for short interactive and test work.
- [Apply a shorter time cap during working hours](/slurm-lua/daytime-time-cap/) Cap time limits more tightly for jobs submitted during weekday working hours in selected partitions, so daytime turnaround stays quick.
- [Shorten jobs to finish before a planned shutdown](/slurm-lua/clamp-time-to-shutdown/) Reduce time limits so jobs end before a planned shutdown time set in the script, and tell the user.
- [Show a site notice on every submission](/slurm-lua/show-notice-from-file/) Print the contents of a small text file to each submitting user.
- [Stop accepting jobs in a partition after a date](/slurm-lua/close-partition-on-date/) Reject submissions to partitions that are being retired once their closing date has passed, and warn during the run-up.
- [Limit an account to set hours of the day](/slurm-lua/restrict-account-to-hours/) Accept jobs from selected accounts only during a daily window, such as a teaching account that should run during lab sessions and not compete with research overnight.
- [Remind users before the allocation period ends](/slurm-lua/warn-allocation-period-end/) In the last days before usage counters reset, remind each submitter of the date so they are not surprised when priorities and remaining hours change overnight.
- [Allow longer jobs at weekends](/slurm-lua/weekend-relaxed-time-cap/) Apply a normal time cap on weekdays and a longer one for jobs submitted from Friday evening to Sunday, when the machine is quieter and long runs disturb fewer people.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
