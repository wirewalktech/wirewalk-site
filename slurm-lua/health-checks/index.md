---
layout: resource
title: "Slurm: Node health checks"
seo_title: "Slurm node health checks: 14 scripts"
description: "HealthCheckProgram scripts that drain nodes with a specific reason. 14 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/health-checks/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "HealthCheckProgram scripts that drain nodes with a specific reason."
no_contact: true
---
14 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Health check: required filesystems are mounted](/slurm-lua/healthcheck-filesystems/) Drain the node when a required filesystem is missing from /proc/mounts or is mounted read-only when it should be writable.
- [Health check: local disk space and inodes](/slurm-lua/healthcheck-disk-space/) Drain the node when any listed local filesystem is above its usage threshold, by space or by inodes.
- [Health check: installed memory matches expectation](/slurm-lua/healthcheck-memory-size/) Drain the node when MemTotal is below what the node should have.
- [Health check: all GPUs are visible](/slurm-lua/healthcheck-gpu-count/) Drain the node when nvidia-smi sees fewer GPUs than the node has.
- [Health check: GPU ECC and retired pages](/slurm-lua/healthcheck-gpu-errors/) Drain the node when a GPU reports uncorrected ECC errors or has pages pending retirement, both signs that the card needs a reset or replacement before it corrupts a job.
- [Health check: InfiniBand port state and rate](/slurm-lua/healthcheck-ib-link/) Drain the node when its InfiniBand port is not Active or has negotiated below the expected rate, reading the values from sysfs so no extra tools are needed.
- [Health check: clock is synchronized](/slurm-lua/healthcheck-time-sync/) Drain the node when chrony reports the clock unsynchronized or off by more than a threshold.
- [Health check: high load on a node with no jobs](/slurm-lua/healthcheck-idle-load/) Drain a node that shows a high load average while Slurm has no job running on it.
- [Health check: swap usage](/slurm-lua/healthcheck-swap-usage/) Drain the node when swap usage is above a threshold.
- [Health check: all CPUs are online](/slurm-lua/healthcheck-cpu-count/) Drain the node when the number of online CPUs is lower than expected.
- [Health check: CPU temperature](/slurm-lua/healthcheck-temperature/) Drain the node when any thermal zone reports a temperature above a threshold, before thermal throttling silently halves the node's performance or the BMC powers it off.
- [Health check: required system services are running](/slurm-lua/healthcheck-services/) Drain the node when a service jobs depend on is not active: munge, the identity daemon, the parallel filesystem client or anything else you list.
- [Health check: uncorrectable memory errors](/slurm-lua/healthcheck-edac-errors/) Drain the node when the kernel's EDAC counters show uncorrectable memory errors, or correctable errors above a threshold that usually precedes a DIMM failure.
- [Health check: node runs the expected kernel](/slurm-lua/healthcheck-kernel-version/) Drain nodes that are not running the expected kernel release, for example after a rolling update where a few nodes missed their reboot.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [GPU requests](/slurm-lua/gpu/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
