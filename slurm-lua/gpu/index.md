---
layout: resource
title: "Slurm: GPU requests"
seo_title: "Slurm gpu requests: 28 scripts"
description: "Route, cap, default and sanity-check GPU requests, including CPU and memory per GPU. 28 tested Slurm scripts with code, settings and install steps."
permalink: /slurm-lua/gpu/
parent_url: /slurm-lua/
parent_title: "Slurm Lua scripts"
nav_section: guides
eyebrow: "Slurm Lua scripts"
summary: "Route, cap, default and sanity-check GPU requests, including CPU and memory per GPU."
no_contact: true
---
28 scripts. Each page has the full source, its settings, install steps and the cases it was checked against.

- [Require a GPU request in GPU partitions](/slurm-lua/require-gpu-in-gpu-partition/) Reject jobs submitted to a GPU partition without asking for a GPU.
- [Reject GPU requests outside GPU partitions](/slurm-lua/block-gpu-outside-gpu-partition/) Reject a GPU request aimed at a partition with no GPUs, and name the right partition.
- [Send GPU jobs to the GPU partition automatically](/slurm-lua/route-gpu-jobs-to-gpu-partition/) When a job asks for GPUs and names no partition, set the GPU partition for it.
- [Cap GPUs requested per node](/slurm-lua/cap-gpus-per-node/) Reject --gpus-per-node or --gres=gpu values above the number of GPUs in one node.
- [Cap total GPUs per Slurm job](/slurm-lua/cap-gpus-per-job/) Limit the GPUs one job can hold, counting per-node requests across nodes and per-task requests across tasks, so no single submission takes the whole GPU pool.
- [Set default CPUs per GPU](/slurm-lua/default-cpus-per-gpu/) Give GPU jobs a sensible number of CPUs per GPU when they set no CPU count, so data loaders have cores to run on without the user knowing the node's core-to-GPU ratio.
- [Cap CPUs per GPU on GPU jobs](/slurm-lua/cap-cpus-per-gpu/) Reject GPU jobs that take more CPUs per GPU than the node's ratio.
- [Set default memory per GPU](/slurm-lua/default-mem-per-gpu/) Give GPU jobs a default --mem-per-gpu when they ask for no memory at all, sized to the node's memory-to-GPU ratio.
- [Cap memory per GPU](/slurm-lua/cap-mem-per-gpu/) Reject --mem-per-gpu above the node's memory share per GPU, so one job cannot take a single GPU together with all of the node's memory.
- [Require a GPU model in GPU requests](/slurm-lua/require-gpu-type/) On clusters with several GPU models, reject requests that do not name one.
- [Reject unknown GPU model names](/slurm-lua/allow-gpu-types-list/) Check the GPU model in a request against the list the cluster actually has, and reject typos such as a10 for a100 with a list of valid names.
- [Restrict GPU models to certain accounts](/slurm-lua/restrict-gpu-type-by-account/) Allow premium GPU models only for listed accounts.
- [Add a default GPU model to untyped requests](/slurm-lua/default-gpu-type/) Rewrite an untyped per-node GPU request to name the cluster's general-purpose model, keeping the scarce high-end GPUs for jobs that ask for them by name.
- [Turn on --gres-flags=enforce-binding for GPU jobs](/slurm-lua/enforce-gres-binding/) Set the enforce-binding flag on GPU jobs so the CPUs they get sit on the same sockets as their GPUs.
- [Cap time limits for GPU jobs](/slurm-lua/cap-gpu-job-time/) Apply a shorter maximum walltime to jobs that request GPUs than to CPU-only jobs in the same partition, so scarce accelerators turn over.
- [Require a time limit on GPU jobs](/slurm-lua/require-time-limit-gpu/) Insist on --time for any job that requests GPUs, even where CPU jobs may fall back to the partition default.
- [Reject --exclusive on shared GPU partitions](/slurm-lua/block-exclusive-on-gpu-partition/) Refuse --exclusive in GPU partitions.
- [Block --gpu-freq requests](/slurm-lua/block-gpu-frequency-requests/) Refuse --gpu-freq.
- [Route GPU jobs to a partition by GPU model](/slurm-lua/route-gpu-type-to-partition/) Pick the partition from the GPU model the job names, when the user gave no partition.
- [Reject jobs mixing several GPU options](/slurm-lua/reject-mixed-gpu-options/) Reject requests that combine --gpus, --gpus-per-node and --gpus-per-task.
- [Assign a GPU QOS to jobs that request GPUs](/slurm-lua/assign-qos-to-gpu-jobs/) Put jobs that request GPUs under a dedicated QOS when the user chose none, so GPU limits and usage reporting live in one place.
- [Require at least one CPU per GPU](/slurm-lua/require-cpu-per-gpu/) Reject GPU jobs that ask for fewer CPUs than GPUs.
- [Cap GPUs per job by charge account](/slurm-lua/cap-gpus-by-account/) Apply a different per-job GPU ceiling to each account from a table in the script, with a default for accounts that are not listed.
- [Reject jobs asking for both gpu and shard GRES](/slurm-lua/block-gpu-and-shard-together/) Reject requests that combine whole GPUs with shard (or MPS) slices.
- [Cap GPU shard requests per job](/slurm-lua/cap-shard-request/) Limit the number of GPU shards one job may request.
- [Bind tasks to their nearest GPU by default](/slurm-lua/set-gpu-bind-closest/) Set --gpu-bind=closest for multi-task GPU jobs that did not choose a binding, so each task uses the GPU attached to its own socket.
- [Let only short CPU jobs onto GPU partitions](/slurm-lua/allow-short-cpu-jobs-on-gpu-nodes/) Allow CPU-only jobs in a GPU partition when they are short enough to be harmless, and reject longer ones.
- [Reject GPU requests with a count of zero](/slurm-lua/reject-gpu-count-zero/) Reject --gpus=0 and --gres=gpu:0.

## Other categories

[Walltime and time limits](/slurm-lua/time-limits/) · [Memory requests](/slurm-lua/memory/) · [CPU, task and node counts](/slurm-lua/cpu-tasks/) · [Partition routing](/slurm-lua/partitions/) · [Accounts, QOS and WCKeys](/slurm-lua/accounts/) · [Priority, nice and holds](/slurm-lua/priority/) · [Job arrays and dependencies](/slurm-lua/arrays-deps/) · [Interactive jobs](/slurm-lua/interactive/) · [Batch script checks](/slurm-lua/script-checks/) · [Output paths and working directories](/slurm-lua/io-paths/) · [Job names, comments and mail](/slurm-lua/naming-mail/) · [Constraints, features and node selection](/slurm-lua/features/) · [Reservations and licenses](/slurm-lua/reservations-licenses/) · [Job environment](/slurm-lua/environment/) · [User and group access](/slurm-lua/users-access/) · [Maintenance windows and time-of-day rules](/slurm-lua/maintenance/) · [Logging and audit](/slurm-lua/audit/) · [Containers, burst buffers and special flags](/slurm-lua/special-flags/) · [cli_filter: client-side defaults](/slurm-lua/cli-defaults/) · [cli_filter: client-side validation](/slurm-lua/cli-validation/) · [cli_filter: hints and logging](/slurm-lua/cli-guidance/) · [Job completion records](/slurm-lua/jobcomp/) · [Burst buffer plugin scripts](/slurm-lua/burst-buffer/) · [Prolog programs](/slurm-lua/prolog/) · [Epilog programs](/slurm-lua/epilog/) · [Controller prolog and epilog](/slurm-lua/controller-hooks/) · [Task and srun prolog and epilog](/slurm-lua/task-hooks/) · [Node health checks](/slurm-lua/health-checks/) · [Power saving, reboot and node features](/slurm-lua/power-boot/) · [Mail, triggers and alerts](/slurm-lua/notifications/) · [Admin utilities](/slurm-lua/admin-tools/) · [Running several rules together](/slurm-lua/framework/)

[All slurm lua scripts](/slurm-lua/) · [Download everything (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz)
