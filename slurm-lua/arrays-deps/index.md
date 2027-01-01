---
layout: resource
title: "Slurm: Job arrays and dependencies"
seo_title: "Slurm job arrays and dependencies: 15 scripts"
description: "Limit array sizes, force throttles and validate dependency strings. 15 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/arrays-deps/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Limit array sizes, force throttles and validate dependency strings."
no_contact: true
---
15 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Cap the number of tasks in a job array](/slurm-lua/cap-array-size/) Reject job arrays with more tasks than a site limit, with a message that says how many were asked for.
- [Require a concurrency limit on large arrays](/slurm-lua/require-array-throttle/) Reject arrays above a size threshold unless they set a throttle (the %N suffix).
- [Add a default throttle to unthrottled arrays](/slurm-lua/add-default-array-throttle/) Append a concurrency limit to any array that has none, so large arrays ramp gently by default while users who set their own %N keep it.
- [Cap the array throttle value](/slurm-lua/cap-array-throttle/) Lower an array's %N throttle when it is above the site maximum.
- [Reject array indexes above MaxArraySize](/slurm-lua/cap-array-max-index/) Check the highest array index against MaxArraySize and explain the limit.
- [Cap the time limit of array tasks](/slurm-lua/cap-array-task-time/) Require array tasks to be short.
- [Cap total CPUs across a job array](/slurm-lua/cap-array-total-cpus/) Limit tasks multiplied by CPUs per task for a whole array, taking the throttle into account when one is set, so an array cannot claim more cores at once than policy allows.
- [Validate --dependency strings at submit time](/slurm-lua/validate-dependency-syntax/) Check the dependency expression for unknown keywords and malformed job ids and reject it with an example.
- [Limit how many jobs one job may depend on](/slurm-lua/cap-dependency-count/) Reject dependency lists longer than a set number of job ids.
- [Cancel jobs whose dependency can never be met](/slurm-lua/kill-jobs-with-invalid-dependency/) Set the kill-on-invalid-dependency flag on every job with a dependency, unless the user chose otherwise.
- [Allow only selected dependency types](/slurm-lua/restrict-dependency-types/) Accept only the dependency keywords the site supports and reject the rest by name, for example to keep aftercorr or singleton out of a cluster where they caused scheduling trouble.
- [Reject dependencies on jobs that do not exist](/slurm-lua/reject-dependency-on-missing-job/) Look each dependency job id up in the controller's job table and reject ids it has never heard of, which are usually typos or jobs that were purged long ago.
- [Allow dependencies only on your own jobs](/slurm-lua/dependency-same-user-only/) Reject a dependency on another user's job.
- [Reject malformed --array specifications](/slurm-lua/reject-unparseable-array-spec/) Validate the array specification and reject reversed ranges, zero steps and stray characters with an example of the correct form.
- [Point out arrays with a single task](/slurm-lua/warn-single-task-array/) Accept but flag an array that has exactly one task.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
