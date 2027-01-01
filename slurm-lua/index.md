---
layout: resource
title: "Slurm Lua script library"
seo_title: "475 Slurm Lua scripts: job_submit, cli_filter, prolog, epilog"
description: "475 single-purpose Slurm Lua scripts: job_submit.lua and cli_filter.lua rules, jobcomp and burst buffer scripts, prologs, epilogs and health checks. Source, settings and test cases for each."
permalink: /slurm-lua/
parent_url: /scheduler-scripts/
parent_title: Scheduler script libraries
nav_section: guides
eyebrow: "475 scripts, one page each"
summary: "475 single-purpose Slurm Lua scripts: job_submit.lua and cli_filter.lua rules, jobcomp and burst buffer scripts, prologs, epilogs and health checks. Source, settings and test cases for each."
---
475 small Lua scripts for Slurm, each doing one job: a `job_submit.lua` rule, a `cli_filter.lua` check, a
`jobcomp.lua` logger, a prolog, an epilog, a health check. Every script is a complete file you can read in a
minute, with its settings at the top, install steps, and the list of cases it was tested against.

Field, option and constant names were checked against the Slurm 26.11.2 source. The scripts run under Lua 5.1
through 5.4. Together they pass 7534 test runs against a mock of the Slurm Lua interface. They have not
been run on your cluster, so start on a test controller.

[Download all scripts (.tar.gz)](/assets/slurm-lua/wirewalk-slurm-lua.tar.gz){: .download-link}
[Run several rules together](/slurm-lua/job-submit-chain/){: .download-link}
[Start from a template](/slurm-lua/job-submit-skeleton/){: .download-link}

<div class="script-search"><label for="script-q">Find a script</label><input id="script-q" type="search" placeholder="for example: gpu, time limit, epilog, mail" autocomplete="off"><p class="small muted" id="script-count" aria-live="polite"></p></div>

## Browse by category

<div class="resource-grid script-cats">
<section class="resource-card"><h3><a href="/slurm-lua/time-limits/">Walltime and time limits</a></h3><p>Require, cap, default and shape job time limits so backfill scheduling has real numbers to work with.</p><p class="small muted">20 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/memory/">Memory requests</a></h3><p>Require, cap and default memory requests, and catch the common per-CPU versus per-node mistakes.</p><p class="small muted">18 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/cpu-tasks/">CPU, task and node counts</a></h3><p>Validate and normalize core, task, thread and node requests before they reach the scheduler.</p><p class="small muted">22 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/gpu/">GPU requests</a></h3><p>Route, cap, default and sanity-check GPU requests, including CPU and memory per GPU.</p><p class="small muted">28 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/partitions/">Partition routing</a></h3><p>Pick, restrict and rewrite partitions based on what a job asks for.</p><p class="small muted">21 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/accounts/">Accounts, QOS and WCKeys</a></h3><p>Enforce charge accounts, assign QOS and keep accounting fields clean.</p><p class="small muted">21 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/priority/">Priority, nice and holds</a></h3><p>Adjust nice values, site priority factors and holds at submission.</p><p class="small muted">13 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/arrays-deps/">Job arrays and dependencies</a></h3><p>Limit array sizes, force throttles and validate dependency strings.</p><p class="small muted">15 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/interactive/">Interactive jobs</a></h3><p>Separate salloc and srun sessions from batch work and keep them short and small.</p><p class="small muted">15 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/script-checks/">Batch script checks</a></h3><p>Inspect the submitted batch script for mistakes and banned patterns.</p><p class="small muted">22 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/io-paths/">Output paths and working directories</a></h3><p>Keep job output and working directories on the right filesystems.</p><p class="small muted">15 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/naming-mail/">Job names, comments and mail</a></h3><p>Normalize job names and comments and control who gets mailed and when.</p><p class="small muted">17 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/features/">Constraints, features and node selection</a></h3><p>Add, require and validate node features, node lists and placement flags.</p><p class="small muted">17 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/reservations-licenses/">Reservations and licenses</a></h3><p>Steer jobs into reservations and make license requests explicit.</p><p class="small muted">12 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/environment/">Job environment</a></h3><p>Read and set batch job environment variables at submission.</p><p class="small muted">11 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/users-access/">User and group access</a></h3><p>Allow, deny and rate-limit submissions by user, host and group.</p><p class="small muted">13 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/maintenance/">Maintenance windows and time-of-day rules</a></h3><p>Apply rules that depend on the clock: maintenance windows, nights and weekends.</p><p class="small muted">11 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/audit/">Logging and audit</a></h3><p>Record what was submitted and what the plugin changed.</p><p class="small muted">12 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/special-flags/">Containers, burst buffers and special flags</a></h3><p>Rules for containers, burst buffer directives, reboot, exclusive and other rarely used options.</p><p class="small muted">13 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/cli-defaults/">cli_filter: client-side defaults</a></h3><p>Set defaults inside sbatch, salloc and srun before the request is sent.</p><p class="small muted">16 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/cli-validation/">cli_filter: client-side validation</a></h3><p>Catch mistakes in the user's terminal before the controller ever sees the job.</p><p class="small muted">22 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/cli-guidance/">cli_filter: hints and logging</a></h3><p>Print advice, record submissions and show job information from the client side.</p><p class="small muted">13 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/jobcomp/">Job completion records</a></h3><p>jobcomp/lua scripts that log, export and react to finished jobs.</p><p class="small muted">20 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/burst-buffer/">Burst buffer plugin scripts</a></h3><p>burst_buffer/lua scripts for staging data, per-job scratch and custom directives.</p><p class="small muted">7 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/prolog/">Prolog programs</a></h3><p>Lua programs that prepare a node before a job starts.</p><p class="small muted">12 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/epilog/">Epilog programs</a></h3><p>Lua programs that clean up a node after a job ends.</p><p class="small muted">13 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/controller-hooks/">Controller prolog and epilog</a></h3><p>PrologSlurmctld and EpilogSlurmctld programs that run on the controller around each job.</p><p class="small muted">7 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/task-hooks/">Task and srun prolog and epilog</a></h3><p>Per-task and per-step programs that run as the user.</p><p class="small muted">9 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/health-checks/">Node health checks</a></h3><p>HealthCheckProgram scripts that drain nodes with a specific reason.</p><p class="small muted">14 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/power-boot/">Power saving, reboot and node features</a></h3><p>ResumeProgram, SuspendProgram, RebootProgram and node feature helpers.</p><p class="small muted">5 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/notifications/">Mail, triggers and alerts</a></h3><p>MailProg replacements and strigger programs.</p><p class="small muted">7 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/admin-tools/">Admin utilities</a></h3><p>Small Lua command-line tools built on squeue, sinfo, sacct and scontrol.</p><p class="small muted">12 scripts</p></section>
<section class="resource-card"><h3><a href="/slurm-lua/framework/">Running several rules together</a></h3><p>Loader and skeleton scripts for combining single-purpose rules into one job_submit.lua.</p><p class="small muted">2 scripts</p></section>
</div>

## How to use these scripts

**Pick the plugin type first.** Rules that must hold no matter what the user does belong in `job_submit.lua`,
which runs inside slurmctld. Friendly checks and defaults that should show up in the user's terminal belong in
`cli_filter.lua`, which runs inside `sbatch`, `salloc` and `srun` and can be bypassed. Anything that touches
the node (scratch directories, GPU state, stray processes) is a prolog, epilog or health check.

**One file per plugin.** Slurm loads a single `job_submit.lua`. The [rule chain loader](/slurm-lua/job-submit-chain/)
runs a list of rule files in order and stops at the first rejection, so you can keep each rule from this
library in its own file under `/etc/slurm/job_submit.d/`.

**Order rules on purpose.** Put rules that fill in defaults first, rules that route next, and rules that
reject last, so limits are checked against the final request.

**Unset is not nil.** Numeric `job_desc` fields the user did not set hold `slurm.NO_VAL`, `slurm.NO_VAL16` or
`slurm.NO_VAL64`, depending on the field width. Every script here compares against the right one.

**Keep slurmctld fast.** `job_submit.lua` and `jobcomp.lua` run inside the controller on every job. Scripts
that read a file or walk the job table say so under "Things to know".

Need a policy that is not here, or help rolling these out? [Tell us what you are trying to enforce](/contact/).

## All 475 scripts

<div id="script-all" markdown="0">
<section class="script-group"><h3 id="time-limits"><a href="/slurm-lua/time-limits/">Walltime and time limits</a></h3><ul>
<li><a href="/slurm-lua/require-time-limit/">Require a time limit on every Slurm job</a> <span>Reject jobs submitted without --time.</span></li>
<li><a href="/slurm-lua/cap-time-limit/">Cap Slurm job time limits cluster-wide</a> <span>Reject any job asking for more walltime than a single cluster-wide maximum, on submit and on scontrol update.</span></li>
<li><a href="/slurm-lua/clamp-time-limit/">Lower oversized time limits instead of rejecting</a> <span>Quietly reduce a time limit that is above the site maximum and tell the user what happened.</span></li>
<li><a href="/slurm-lua/default-time-limit-by-partition/">Set a default time limit per partition</a> <span>Fill in a short default time limit when the user gave none, using a table keyed by partition.</span></li>
<li><a href="/slurm-lua/reject-unlimited-time/">Reject jobs that ask for unlimited time</a> <span>Refuse --time=UNLIMITED (and --time=0, which means the same).</span></li>
<li><a href="/slurm-lua/round-time-limit-up/">Round time limits up to a fixed step</a> <span>Round each time limit up to the next multiple of a step such as 15 minutes.</span></li>
<li><a href="/slurm-lua/time-limit-vs-partition-max/">Reject time limits above the partition MaxTime</a> <span>Compare the request with the MaxTime of the partition it names and reject it straight away with a clear message.</span></li>
<li><a href="/slurm-lua/cap-time-by-partition-table/">Apply per-partition time caps from a table</a> <span>Enforce time caps that are tighter than the partitions' own MaxTime, from a table in the script.</span></li>
<li><a href="/slurm-lua/set-time-min-for-backfill/">Set --time-min so backfill can shrink jobs</a> <span>Give every job a minimum time equal to a fraction of its time limit when the user set none.</span></li>
<li><a href="/slurm-lua/reject-time-min-above-limit/">Reject --time-min larger than --time</a> <span>Catch a minimum time that is greater than the time limit.</span></li>
<li><a href="/slurm-lua/cap-node-hours/">Cap node-hours per Slurm job</a> <span>Limit nodes multiplied by walltime for a single job.</span></li>
<li><a href="/slurm-lua/cap-core-hours/">Cap core-hours per Slurm job</a> <span>Limit CPUs multiplied by walltime for one job.</span></li>
<li><a href="/slurm-lua/warn-long-time-limit/">Warn users about very long time limits</a> <span>Accept the job but print a reminder when the time limit is longer than a threshold.</span></li>
<li><a href="/slurm-lua/cap-time-by-account/">Cap time limits by charge account</a> <span>Apply different maximum time limits to different accounts, with a default for everyone else.</span></li>
<li><a href="/slurm-lua/require-time-for-large-jobs/">Require a time limit only on multi-node jobs</a> <span>Let small jobs fall back to the partition default but insist on an explicit --time once a job asks for more than a set number of nodes.</span></li>
<li><a href="/slurm-lua/limit-begin-time-horizon/">Limit how far ahead --begin can defer a job</a> <span>Reject jobs whose --begin time is further in the future than a set number of days.</span></li>
<li><a href="/slurm-lua/scale-time-limit-slow-partition/">Scale time limits on slower hardware partitions</a> <span>Multiply the requested time limit by a factor when the job goes to a partition of older, slower nodes, so a script tuned for the fast partition does not time out there.</span></li>
<li><a href="/slurm-lua/default-time-limit-by-qos/">Set a default time limit from the QOS</a> <span>Fill in a missing time limit from a table keyed by QOS name.</span></li>
<li><a href="/slurm-lua/min-time-limit-floor/">Raise very short time limits to a floor</a> <span>Bump time limits below a floor up to the floor.</span></li>
<li><a href="/slurm-lua/cap-gpu-hours/">Cap GPU-hours per Slurm job</a> <span>Limit GPUs multiplied by walltime for a single job.</span></li>
</ul></section>
<section class="script-group"><h3 id="memory"><a href="/slurm-lua/memory/">Memory requests</a></h3><ul>
<li><a href="/slurm-lua/require-memory-request/">Require a memory request on every Slurm job</a> <span>Reject jobs that give neither --mem nor --mem-per-cpu (nor --mem-per-gpu).</span></li>
<li><a href="/slurm-lua/cap-mem-per-cpu/">Cap memory per CPU on Slurm jobs</a> <span>Reject --mem-per-cpu values above what a core's share of node memory is.</span></li>
<li><a href="/slurm-lua/cap-mem-per-node/">Cap memory per node on Slurm jobs</a> <span>Reject --mem requests larger than the biggest node can supply.</span></li>
<li><a href="/slurm-lua/default-mem-per-cpu/">Set a default memory per CPU</a> <span>Give jobs with no memory request a per-CPU default and tell the user.</span></li>
<li><a href="/slurm-lua/default-mem-by-partition/">Set default memory per CPU by partition</a> <span>Apply a different default memory per CPU depending on the partition, for clusters where node types differ a lot in memory per core.</span></li>
<li><a href="/slurm-lua/convert-mem-per-cpu-to-cpus/">Raise CPUs per task to cover a large --mem-per-cpu</a> <span>When memory per CPU is above a core's share, raise cpus-per-task so the job is charged for the cores whose memory it takes, and lower memory per CPU to match.</span></li>
<li><a href="/slurm-lua/reject-mem-zero/">Reject --mem=0 on shared partitions</a> <span>Refuse --mem=0, which asks for all memory on every allocated node.</span></li>
<li><a href="/slurm-lua/min-memory-floor/">Raise tiny memory requests to a floor</a> <span>Lift memory requests below a floor up to the floor.</span></li>
<li><a href="/slurm-lua/cap-total-job-memory/">Cap total memory across all nodes of a job</a> <span>Limit memory per node multiplied by node count.</span></li>
<li><a href="/slurm-lua/warn-mem-near-node-size/">Warn when --mem is close to a whole node</a> <span>Tell the user when a per-node memory request is within a few percent of total node memory.</span></li>
<li><a href="/slurm-lua/cap-memory-by-account/">Cap per-node memory by charge account</a> <span>Apply a lower memory ceiling to selected accounts, such as trial or teaching accounts, while leaving research accounts at the hardware limit.</span></li>
<li><a href="/slurm-lua/reject-mem-over-partition-max/">Reject memory above the partition MaxMemPerNode</a> <span>Check --mem against the MaxMemPerNode of the requested partition and say which partition and which limit were hit, instead of leaving the job pending.</span></li>
<li><a href="/slurm-lua/require-mem-on-shared-partitions/">Require --mem only on shared partitions</a> <span>Insist on a memory request for partitions where nodes are shared, and skip the check on whole-node partitions where memory is implied by the node.</span></li>
<li><a href="/slurm-lua/round-memory-to-gb/">Round memory requests up to whole gigabytes</a> <span>Round per-node memory requests up to the next gigabyte.</span></li>
<li><a href="/slurm-lua/cap-tmp-disk-request/">Cap --tmp local disk requests</a> <span>Reject --tmp values larger than the local scratch any node has.</span></li>
<li><a href="/slurm-lua/default-tmp-disk/">Set a default --tmp local disk request</a> <span>Give every job a small default --tmp so the scheduler avoids nodes whose local disk is nearly full or missing.</span></li>
<li><a href="/slurm-lua/reject-mem-per-cpu-on-gpu-partition/">Require --mem-per-gpu or --mem on GPU partitions</a> <span>On GPU partitions, refuse --mem-per-cpu and ask for --mem or --mem-per-gpu.</span></li>
<li><a href="/slurm-lua/cap-memory-per-task/">Cap memory per task</a> <span>Limit memory per task (memory per CPU times CPUs per task).</span></li>
</ul></section>
<section class="script-group"><h3 id="cpu-tasks"><a href="/slurm-lua/cpu-tasks/">CPU, task and node counts</a></h3><ul>
<li><a href="/slurm-lua/cap-cpus-per-task/">Cap CPUs per task at the node core count</a> <span>Reject --cpus-per-task values larger than the cores on the biggest node.</span></li>
<li><a href="/slurm-lua/cap-total-cpus/">Cap total CPUs per Slurm job</a> <span>Reject jobs whose task count times CPUs per task is above a per-job ceiling.</span></li>
<li><a href="/slurm-lua/cap-node-count/">Cap the number of nodes per Slurm job</a> <span>Reject jobs that ask for more nodes than a site-wide ceiling, checking the minimum node count on submit and on update.</span></li>
<li><a href="/slurm-lua/default-no-hyperthreads/">Default jobs to one thread per core</a> <span>Set threads-per-core to 1 when the user did not choose, so each task gets a physical core.</span></li>
<li><a href="/slurm-lua/require-fixed-node-count/">Reject node ranges such as -N 2-8</a> <span>Refuse jobs whose minimum and maximum node counts differ.</span></li>
<li><a href="/slurm-lua/reject-fewer-tasks-than-nodes/">Reject jobs with fewer tasks than nodes</a> <span>Catch -N larger than -n.</span></li>
<li><a href="/slurm-lua/single-node-partition-guard/">Keep multi-node jobs out of serial partitions</a> <span>Reject jobs asking for more than one node in partitions meant for single-node work, with a message that names the partition to use instead.</span></li>
<li><a href="/slurm-lua/require-tasks-on-multi-node-jobs/">Require a task count on multi-node jobs</a> <span>Reject multi-node jobs that set neither --ntasks nor --ntasks-per-node.</span></li>
<li><a href="/slurm-lua/cap-ntasks-per-node/">Cap --ntasks-per-node at the node core count</a> <span>Reject --ntasks-per-node above the core count of a node, taking CPUs per task into account, before the scheduler has to work out that no node fits.</span></li>
<li><a href="/slurm-lua/round-cpus-to-whole-cores/">Round CPUs per task up to whole cores</a> <span>On hyperthreaded nodes, round an odd --cpus-per-task up to the next even number so a task never shares a physical core with another job's thread.</span></li>
<li><a href="/slurm-lua/block-cpu-freq-requests/">Block user --cpu-freq requests</a> <span>Refuse --cpu-freq on submission.</span></li>
<li><a href="/slurm-lua/prefer-min-node-count/">Pack jobs onto the fewest nodes</a> <span>Set the --use-min-nodes flag on every job so that a request with a node range is placed on the smallest node count that satisfies it, leaving whole nodes free for larger work.</span></li>
<li><a href="/slurm-lua/block-spread-job/">Remove --spread-job from submissions</a> <span>Clear the --spread-job flag, which spreads a job over as many nodes as possible.</span></li>
<li><a href="/slurm-lua/reject-small-jobs-in-large-partition/">Keep small jobs out of the large-job partition</a> <span>Reject jobs below a minimum node count in a partition reserved for large runs, so that partition is not filled node by node with serial work.</span></li>
<li><a href="/slurm-lua/strip-socket-core-constraints/">Remove socket and core layout constraints</a> <span>Clear --sockets-per-node and --cores-per-socket from requests.</span></li>
<li><a href="/slurm-lua/reject-contiguous/">Reject --contiguous node requests</a> <span>Refuse --contiguous.</span></li>
<li><a href="/slurm-lua/block-core-spec/">Block --core-spec and --thread-spec</a> <span>Refuse user requests for specialized cores or threads.</span></li>
<li><a href="/slurm-lua/require-whole-node-cpu-multiples/">Require whole-node CPU counts on exclusive partitions</a> <span>On partitions that allocate whole nodes, reject task counts that are not a multiple of the node's core count, so users see what they will be charged for.</span></li>
<li><a href="/slurm-lua/cap-task-count/">Cap the number of tasks per job</a> <span>Reject jobs with more tasks than a set ceiling.</span></li>
<li><a href="/slurm-lua/warn-one-task-many-nodes/">Warn about multi-node jobs with a single task</a> <span>Accept but flag a job that asks for several nodes and exactly one task.</span></li>
<li><a href="/slurm-lua/cap-mincpus-per-node/">Cap --mincpus at the node core count</a> <span>Reject --mincpus values that no node can satisfy.</span></li>
<li><a href="/slurm-lua/cap-cpus-per-task-by-partition/">Cap CPUs per task by partition</a> <span>Apply a per-partition ceiling on --cpus-per-task from a table, for clusters whose partitions have different core counts per node.</span></li>
</ul></section>
<section class="script-group"><h3 id="gpu"><a href="/slurm-lua/gpu/">GPU requests</a></h3><ul>
<li><a href="/slurm-lua/require-gpu-in-gpu-partition/">Require a GPU request in GPU partitions</a> <span>Reject jobs submitted to a GPU partition without asking for a GPU.</span></li>
<li><a href="/slurm-lua/block-gpu-outside-gpu-partition/">Reject GPU requests outside GPU partitions</a> <span>Reject a GPU request aimed at a partition with no GPUs, and name the right partition.</span></li>
<li><a href="/slurm-lua/route-gpu-jobs-to-gpu-partition/">Send GPU jobs to the GPU partition automatically</a> <span>When a job asks for GPUs and names no partition, set the GPU partition for it.</span></li>
<li><a href="/slurm-lua/cap-gpus-per-node/">Cap GPUs requested per node</a> <span>Reject --gpus-per-node or --gres=gpu values above the number of GPUs in one node.</span></li>
<li><a href="/slurm-lua/cap-gpus-per-job/">Cap total GPUs per Slurm job</a> <span>Limit the GPUs one job can hold, counting per-node requests across nodes and per-task requests across tasks, so no single submission takes the whole GPU pool.</span></li>
<li><a href="/slurm-lua/default-cpus-per-gpu/">Set default CPUs per GPU</a> <span>Give GPU jobs a sensible number of CPUs per GPU when they set no CPU count, so data loaders have cores to run on without the user knowing the node's core-to-GPU ratio.</span></li>
<li><a href="/slurm-lua/cap-cpus-per-gpu/">Cap CPUs per GPU on GPU jobs</a> <span>Reject GPU jobs that take more CPUs per GPU than the node's ratio.</span></li>
<li><a href="/slurm-lua/default-mem-per-gpu/">Set default memory per GPU</a> <span>Give GPU jobs a default --mem-per-gpu when they ask for no memory at all, sized to the node's memory-to-GPU ratio.</span></li>
<li><a href="/slurm-lua/cap-mem-per-gpu/">Cap memory per GPU</a> <span>Reject --mem-per-gpu above the node's memory share per GPU, so one job cannot take a single GPU together with all of the node's memory.</span></li>
<li><a href="/slurm-lua/require-gpu-type/">Require a GPU model in GPU requests</a> <span>On clusters with several GPU models, reject requests that do not name one.</span></li>
<li><a href="/slurm-lua/allow-gpu-types-list/">Reject unknown GPU model names</a> <span>Check the GPU model in a request against the list the cluster actually has, and reject typos such as a10 for a100 with a list of valid names.</span></li>
<li><a href="/slurm-lua/restrict-gpu-type-by-account/">Restrict GPU models to certain accounts</a> <span>Allow premium GPU models only for listed accounts.</span></li>
<li><a href="/slurm-lua/default-gpu-type/">Add a default GPU model to untyped requests</a> <span>Rewrite an untyped per-node GPU request to name the cluster's general-purpose model, keeping the scarce high-end GPUs for jobs that ask for them by name.</span></li>
<li><a href="/slurm-lua/enforce-gres-binding/">Turn on --gres-flags=enforce-binding for GPU jobs</a> <span>Set the enforce-binding flag on GPU jobs so the CPUs they get sit on the same sockets as their GPUs.</span></li>
<li><a href="/slurm-lua/cap-gpu-job-time/">Cap time limits for GPU jobs</a> <span>Apply a shorter maximum walltime to jobs that request GPUs than to CPU-only jobs in the same partition, so scarce accelerators turn over.</span></li>
<li><a href="/slurm-lua/require-time-limit-gpu/">Require a time limit on GPU jobs</a> <span>Insist on --time for any job that requests GPUs, even where CPU jobs may fall back to the partition default.</span></li>
<li><a href="/slurm-lua/block-exclusive-on-gpu-partition/">Reject --exclusive on shared GPU partitions</a> <span>Refuse --exclusive in GPU partitions.</span></li>
<li><a href="/slurm-lua/block-gpu-frequency-requests/">Block --gpu-freq requests</a> <span>Refuse --gpu-freq.</span></li>
<li><a href="/slurm-lua/route-gpu-type-to-partition/">Route GPU jobs to a partition by GPU model</a> <span>Pick the partition from the GPU model the job names, when the user gave no partition.</span></li>
<li><a href="/slurm-lua/reject-mixed-gpu-options/">Reject jobs mixing several GPU options</a> <span>Reject requests that combine --gpus, --gpus-per-node and --gpus-per-task.</span></li>
<li><a href="/slurm-lua/assign-qos-to-gpu-jobs/">Assign a GPU QOS to jobs that request GPUs</a> <span>Put jobs that request GPUs under a dedicated QOS when the user chose none, so GPU limits and usage reporting live in one place.</span></li>
<li><a href="/slurm-lua/require-cpu-per-gpu/">Require at least one CPU per GPU</a> <span>Reject GPU jobs that ask for fewer CPUs than GPUs.</span></li>
<li><a href="/slurm-lua/cap-gpus-by-account/">Cap GPUs per job by charge account</a> <span>Apply a different per-job GPU ceiling to each account from a table in the script, with a default for accounts that are not listed.</span></li>
<li><a href="/slurm-lua/block-gpu-and-shard-together/">Reject jobs asking for both gpu and shard GRES</a> <span>Reject requests that combine whole GPUs with shard (or MPS) slices.</span></li>
<li><a href="/slurm-lua/cap-shard-request/">Cap GPU shard requests per job</a> <span>Limit the number of GPU shards one job may request.</span></li>
<li><a href="/slurm-lua/set-gpu-bind-closest/">Bind tasks to their nearest GPU by default</a> <span>Set --gpu-bind=closest for multi-task GPU jobs that did not choose a binding, so each task uses the GPU attached to its own socket.</span></li>
<li><a href="/slurm-lua/allow-short-cpu-jobs-on-gpu-nodes/">Let only short CPU jobs onto GPU partitions</a> <span>Allow CPU-only jobs in a GPU partition when they are short enough to be harmless, and reject longer ones.</span></li>
<li><a href="/slurm-lua/reject-gpu-count-zero/">Reject GPU requests with a count of zero</a> <span>Reject --gpus=0 and --gres=gpu:0.</span></li>
</ul></section>
<section class="script-group"><h3 id="partitions"><a href="/slurm-lua/partitions/">Partition routing</a></h3><ul>
<li><a href="/slurm-lua/route-by-time-limit/">Route jobs to a partition by time limit</a> <span>Choose a partition from the time limit when the user named none: short jobs to the debug partition, long ones to the long partition, the rest to the default.</span></li>
<li><a href="/slurm-lua/route-bigmem-by-memory/">Route large-memory jobs to the bigmem partition</a> <span>Move a job to the large-memory partition when its per-node memory request is more than a standard node has and the user named no partition.</span></li>
<li><a href="/slurm-lua/route-by-node-count/">Route jobs to a partition by node count</a> <span>Send wide jobs to the partition built for them and everything else to the general partition, when the submission names no partition.</span></li>
<li><a href="/slurm-lua/reject-unknown-partition/">Reject unknown or inaccessible partition names</a> <span>Reject a partition name the user cannot use and list the ones they can.</span></li>
<li><a href="/slurm-lua/add-overflow-partition/">Add an overflow partition to every request</a> <span>Append a second partition to single-partition requests so the job starts in whichever has room first.</span></li>
<li><a href="/slurm-lua/reject-multi-partition/">Reject jobs that list several partitions</a> <span>Refuse -p with a comma-separated list.</span></li>
<li><a href="/slurm-lua/cap-partition-list-length/">Limit how many partitions a job may list</a> <span>Allow multi-partition submissions but cap the number of partitions.</span></li>
<li><a href="/slurm-lua/alias-retired-partitions/">Rewrite retired partition names to new ones</a> <span>Map old partition names onto their replacements at submit time, with a notice.</span></li>
<li><a href="/slurm-lua/default-partition-by-account/">Choose the default partition from the account</a> <span>When no partition is named, pick one from the charge account.</span></li>
<li><a href="/slurm-lua/default-partition-by-submit-host/">Choose the default partition from the submit host</a> <span>Pick the default partition from the login node the job was submitted on, for sites with separate login nodes per cluster section or architecture.</span></li>
<li><a href="/slurm-lua/warn-partition-down/">Warn when a job targets a partition that is down</a> <span>Tell the user at submit time that the partition they chose is not currently starting jobs, so they are not left wondering why nothing runs.</span></li>
<li><a href="/slurm-lua/route-serial-jobs/">Route single-core jobs to a serial partition</a> <span>Send one-task, one-CPU, one-node jobs to a partition of shared nodes when the user names none, keeping them from nibbling at nodes reserved for parallel work.</span></li>
<li><a href="/slurm-lua/route-array-jobs/">Route job arrays to a high-throughput partition</a> <span>Send job arrays to a partition tuned for many small jobs when the user picked none, so thousands of array tasks do not slow scheduling for everyone else.</span></li>
<li><a href="/slurm-lua/debug-partition-guard/">Keep the debug partition for small test jobs</a> <span>Reject arrays, large task counts and held-open jobs in the debug partition so it stays free for the quick tests it exists for.</span></li>
<li><a href="/slurm-lua/route-exclusive-jobs/">Route --exclusive jobs to the whole-node partition</a> <span>Move jobs that ask for --exclusive and name no partition to the partition that allocates whole nodes, instead of letting them empty out shared nodes.</span></li>
<li><a href="/slurm-lua/pick-partition-by-walltime-fit/">Pick the first partition whose MaxTime fits the job</a> <span>Walk an ordered list of partitions and choose the first one whose MaxTime covers the requested time limit, using the live partition settings instead of a copy in the script.</span></li>
<li><a href="/slurm-lua/require-explicit-partition/">Require every job to name a partition</a> <span>Reject jobs that rely on the default partition.</span></li>
<li><a href="/slurm-lua/add-scavenger-partition/">Add a preemptible partition to requeueable jobs</a> <span>Append the preemptible scavenger partition to jobs that allow requeue, so they can start early on idle owner nodes.</span></li>
<li><a href="/slurm-lua/normalize-partition-case/">Lowercase partition names in submissions</a> <span>Convert the partition name to lower case before Slurm looks it up.</span></li>
<li><a href="/slurm-lua/route-by-qos/">Choose the partition from the requested QOS</a> <span>Set the partition from the QOS when only a QOS was given.</span></li>
<li><a href="/slurm-lua/block-account-in-partition/">Block certain accounts from certain partitions</a> <span>Keep listed accounts out of listed partitions with a clear message, for cases where AllowAccounts would need every other account spelled out.</span></li>
</ul></section>
<section class="script-group"><h3 id="accounts"><a href="/slurm-lua/accounts/">Accounts, QOS and WCKeys</a></h3><ul>
<li><a href="/slurm-lua/require-account/">Require an explicit account on every job</a> <span>Reject jobs submitted without -A.</span></li>
<li><a href="/slurm-lua/default-account-by-gid/">Set the account from the primary group id</a> <span>Fill in the account from a table of group ids when none was given, for sites whose accounts mirror Unix groups but whose users have no default association set.</span></li>
<li><a href="/slurm-lua/validate-account-format/">Validate the format of account names</a> <span>Reject account names that do not match the site's naming pattern before they reach accounting, with a message showing what a valid name looks like.</span></li>
<li><a href="/slurm-lua/reject-expired-accounts/">Reject jobs charged to expired accounts</a> <span>Refuse submissions against accounts whose end date has passed, from a table of dates in the script.</span></li>
<li><a href="/slurm-lua/require-qos/">Require an explicit QOS on every job</a> <span>Reject jobs submitted without --qos on clusters where the QOS decides priority and charging and there is no safe default.</span></li>
<li><a href="/slurm-lua/default-qos-by-partition/">Set the default QOS from the partition</a> <span>Assign a QOS based on the partition when the user gave none, so per-partition limits can live in QOS definitions without users having to type two options.</span></li>
<li><a href="/slurm-lua/qos-by-time-limit/">Assign a QOS from the job time limit</a> <span>Choose short, normal or long QOS from the time limit when no QOS was requested, so shorter jobs get the higher priority their QOS carries automatically.</span></li>
<li><a href="/slurm-lua/explain-qos-not-allowed/">Explain which QOS a user may request</a> <span>Reject a QOS that is not attached to the user's association and list the ones that are.</span></li>
<li><a href="/slurm-lua/block-suspended-associations/">Reject jobs from associations marked suspended</a> <span>Refuse submissions when the association's Comment field contains a keyword such as SUSPENDED.</span></li>
<li><a href="/slurm-lua/restrict-qos-to-accounts/">Restrict a QOS to listed accounts</a> <span>Allow selected QOS names only for particular accounts from a table in the script, as a quick override on top of what the accounting database grants.</span></li>
<li><a href="/slurm-lua/require-wckey/">Require a WCKey on every job</a> <span>Reject jobs without --wckey, for sites that use workload characterization keys to split usage by grant or work package inside one account.</span></li>
<li><a href="/slurm-lua/validate-wckey-format/">Validate the format of WCKeys</a> <span>Check --wckey against a naming pattern so free-text values do not pollute the accounting database with hundreds of one-off keys.</span></li>
<li><a href="/slurm-lua/default-wckey-from-account/">Default the WCKey to the account name</a> <span>Set the WCKey to the account name when none is given, so WCKey-based reports have no empty rows while users who need a finer key can still set one.</span></li>
<li><a href="/slurm-lua/normalize-account-case/">Lowercase account names in submissions</a> <span>Convert -A values to lower case.</span></li>
<li><a href="/slurm-lua/limit-high-priority-qos-size/">Limit the size of jobs in a high-priority QOS</a> <span>Accept the high-priority QOS only for jobs under a CPU and time ceiling, so the fast lane stays fast and cannot be used to jump the queue with large production runs.</span></li>
<li><a href="/slurm-lua/require-comment-for-urgent-qos/">Require a justification for the urgent QOS</a> <span>Accept the urgent QOS only when the job carries a --comment explaining why.</span></li>
<li><a href="/slurm-lua/account-from-workdir/">Derive the account from the project directory</a> <span>Set the account from the job's working directory when it sits under a project tree such as /projects/NAME, so jobs launched from a project's space are charged to that project.</span></li>
<li><a href="/slurm-lua/require-account-matches-workdir/">Require the account to match the project directory</a> <span>Reject jobs run from one project's directory but charged to another project.</span></li>
<li><a href="/slurm-lua/preemptible-qos-requires-requeue/">Make jobs in the preemptible QOS requeueable</a> <span>Turn on requeue for jobs in the preemptible QOS that did not choose.</span></li>
<li><a href="/slurm-lua/block-root-account/">Block user jobs charged to the root account</a> <span>Reject jobs from ordinary users that name the root account.</span></li>
<li><a href="/slurm-lua/pick-highest-priority-qos/">Pick the user's highest-priority QOS automatically</a> <span>When no QOS is requested, choose the one with the highest priority among those attached to the user's association, using the controller's own QOS priority values.</span></li>
</ul></section>
<section class="script-group"><h3 id="priority"><a href="/slurm-lua/priority/">Priority, nice and holds</a></h3><ul>
<li><a href="/slurm-lua/nice-large-arrays/">Add a nice value to large job arrays</a> <span>Lower the priority of big job arrays a little by adding a nice value, so a ten-thousand-task array does not sit in front of everyone's single jobs.</span></li>
<li><a href="/slurm-lua/nice-by-job-size/">Scale nice value with job size</a> <span>Add a nice value proportional to the CPUs a job requests, nudging small jobs ahead.</span></li>
<li><a href="/slurm-lua/nice-by-account/">Apply a nice value by charge account</a> <span>Add a fixed nice value to jobs from listed accounts, for example accounts that have used up their allocation but are still allowed to run at the back of the queue.</span></li>
<li><a href="/slurm-lua/site-factor-by-account/">Set the site priority factor by account</a> <span>Set the site factor of the multifactor priority plugin from a table of accounts.</span></li>
<li><a href="/slurm-lua/site-factor-short-jobs/">Boost short jobs with the site priority factor</a> <span>Give jobs under a time threshold a site factor bonus so they move through the queue quickly, without defining a separate QOS for them.</span></li>
<li><a href="/slurm-lua/hold-large-jobs-for-review/">Hold very large jobs for administrator review</a> <span>Accept jobs above a size threshold but submit them held, and tell the user.</span></li>
<li><a href="/slurm-lua/block-user-priority-option/">Ignore user-supplied --priority values</a> <span>Clear --priority values sent by ordinary users while leaving --hold (priority 0) alone.</span></li>
<li><a href="/slurm-lua/nice-by-time-limit/">Scale nice value with requested walltime</a> <span>Add nice points in proportion to the hours requested, so that among otherwise equal jobs the shorter ones go first.</span></li>
<li><a href="/slurm-lua/site-factor-from-qos-priority/">Copy QOS priority into the site factor</a> <span>Set the site factor to a multiple of the job's QOS priority.</span></li>
<li><a href="/slurm-lua/site-factor-debug-partition/">Boost jobs in the debug partition</a> <span>Give jobs in the debug partition a site factor bonus so test jobs start promptly even when the partition shares nodes with production work.</span></li>
<li><a href="/slurm-lua/hold-jobs-for-listed-users/">Submit jobs from listed users in held state</a> <span>Hold every job from users named in a file, for example new accounts waiting for training or users under investigation.</span></li>
<li><a href="/slurm-lua/cap-user-nice/">Cap how much nice a user can add</a> <span>Limit user-supplied positive nice values.</span></li>
<li><a href="/slurm-lua/deprioritize-gpu-hoarding/">Add nice to jobs asking for many GPUs</a> <span>Add a nice value that grows with the number of GPUs requested, so one-GPU jobs are not stuck behind a wall of eight-GPU submissions from a single group.</span></li>
</ul></section>
<section class="script-group"><h3 id="arrays-deps"><a href="/slurm-lua/arrays-deps/">Job arrays and dependencies</a></h3><ul>
<li><a href="/slurm-lua/cap-array-size/">Cap the number of tasks in a job array</a> <span>Reject job arrays with more tasks than a site limit, with a message that says how many were asked for.</span></li>
<li><a href="/slurm-lua/require-array-throttle/">Require a concurrency limit on large arrays</a> <span>Reject arrays above a size threshold unless they set a throttle (the %N suffix).</span></li>
<li><a href="/slurm-lua/add-default-array-throttle/">Add a default throttle to unthrottled arrays</a> <span>Append a concurrency limit to any array that has none, so large arrays ramp gently by default while users who set their own %N keep it.</span></li>
<li><a href="/slurm-lua/cap-array-throttle/">Cap the array throttle value</a> <span>Lower an array's %N throttle when it is above the site maximum.</span></li>
<li><a href="/slurm-lua/cap-array-max-index/">Reject array indexes above MaxArraySize</a> <span>Check the highest array index against MaxArraySize and explain the limit.</span></li>
<li><a href="/slurm-lua/cap-array-task-time/">Cap the time limit of array tasks</a> <span>Require array tasks to be short.</span></li>
<li><a href="/slurm-lua/cap-array-total-cpus/">Cap total CPUs across a job array</a> <span>Limit tasks multiplied by CPUs per task for a whole array, taking the throttle into account when one is set, so an array cannot claim more cores at once than policy allows.</span></li>
<li><a href="/slurm-lua/validate-dependency-syntax/">Validate --dependency strings at submit time</a> <span>Check the dependency expression for unknown keywords and malformed job ids and reject it with an example.</span></li>
<li><a href="/slurm-lua/cap-dependency-count/">Limit how many jobs one job may depend on</a> <span>Reject dependency lists longer than a set number of job ids.</span></li>
<li><a href="/slurm-lua/kill-jobs-with-invalid-dependency/">Cancel jobs whose dependency can never be met</a> <span>Set the kill-on-invalid-dependency flag on every job with a dependency, unless the user chose otherwise.</span></li>
<li><a href="/slurm-lua/restrict-dependency-types/">Allow only selected dependency types</a> <span>Accept only the dependency keywords the site supports and reject the rest by name, for example to keep aftercorr or singleton out of a cluster where they caused scheduling trouble.</span></li>
<li><a href="/slurm-lua/reject-dependency-on-missing-job/">Reject dependencies on jobs that do not exist</a> <span>Look each dependency job id up in the controller's job table and reject ids it has never heard of, which are usually typos or jobs that were purged long ago.</span></li>
<li><a href="/slurm-lua/dependency-same-user-only/">Allow dependencies only on your own jobs</a> <span>Reject a dependency on another user's job.</span></li>
<li><a href="/slurm-lua/reject-unparseable-array-spec/">Reject malformed --array specifications</a> <span>Validate the array specification and reject reversed ranges, zero steps and stray characters with an example of the correct form.</span></li>
<li><a href="/slurm-lua/warn-single-task-array/">Point out arrays with a single task</a> <span>Accept but flag an array that has exactly one task.</span></li>
</ul></section>
<section class="script-group"><h3 id="interactive"><a href="/slurm-lua/interactive/">Interactive jobs</a></h3><ul>
<li><a href="/slurm-lua/cap-interactive-time/">Cap the time limit of interactive jobs</a> <span>Limit salloc and srun sessions to a few hours.</span></li>
<li><a href="/slurm-lua/default-interactive-time/">Set a short default time for interactive jobs</a> <span>Give interactive sessions a short default time limit when none is set, instead of the partition default meant for batch jobs.</span></li>
<li><a href="/slurm-lua/cap-interactive-cpus/">Cap CPUs for interactive jobs</a> <span>Keep interactive sessions small by rejecting those that ask for more than a handful of CPUs.</span></li>
<li><a href="/slurm-lua/cap-interactive-gpus/">Limit interactive jobs to one GPU</a> <span>Allow interactive GPU sessions for debugging but cap them at a small GPU count, since an interactive shell keeps its GPUs allocated even while the user is reading documentation.</span></li>
<li><a href="/slurm-lua/route-interactive-jobs/">Route interactive jobs to an interactive partition</a> <span>Send salloc and srun sessions to the partition set aside for them when the user named none, so they start quickly and stay off production nodes.</span></li>
<li><a href="/slurm-lua/block-interactive-in-batch-partitions/">Block interactive jobs in batch-only partitions</a> <span>Reject salloc and srun allocations in partitions reserved for batch work and name the partition meant for interactive use.</span></li>
<li><a href="/slurm-lua/block-batch-in-interactive-partition/">Block batch jobs in the interactive partition</a> <span>Reject sbatch submissions to the interactive partition so it is not filled with batch work that makes people wait for a shell.</span></li>
<li><a href="/slurm-lua/interactive-qos/">Put interactive jobs under an interactive QOS</a> <span>Assign a dedicated QOS to interactive sessions that did not pick one.</span></li>
<li><a href="/slurm-lua/cap-interactive-nodes/">Limit interactive jobs to one node</a> <span>Reject interactive allocations spanning several nodes.</span></li>
<li><a href="/slurm-lua/interactive-priority-boost/">Boost the priority of interactive jobs</a> <span>Give interactive sessions a site factor bonus so a person waiting at a prompt gets nodes ahead of batch jobs that can wait.</span></li>
<li><a href="/slurm-lua/block-interactive-exclusive/">Reject --exclusive on interactive jobs</a> <span>Refuse --exclusive for salloc and srun sessions.</span></li>
<li><a href="/slurm-lua/require-interactive-time/">Require a time limit on interactive jobs</a> <span>Insist that interactive sessions state how long they need, even where batch jobs may use the partition default.</span></li>
<li><a href="/slurm-lua/cap-interactive-memory/">Cap memory for interactive jobs</a> <span>Limit per-node memory for interactive sessions so exploratory work cannot take a large-memory node away from the batch jobs queued for it.</span></li>
<li><a href="/slurm-lua/interactive-no-requeue/">Turn off requeue for interactive jobs</a> <span>Mark interactive allocations as not requeueable.</span></li>
<li><a href="/slurm-lua/block-interactive-from-compute-nodes/">Block nested allocations from compute nodes</a> <span>Reject interactive allocations requested from a compute node.</span></li>
</ul></section>
<section class="script-group"><h3 id="script-checks"><a href="/slurm-lua/script-checks/">Batch script checks</a></h3><ul>
<li><a href="/slurm-lua/require-shebang/">Require a shebang line in batch scripts</a> <span>Reject batch scripts whose first line is not an interpreter line.</span></li>
<li><a href="/slurm-lua/reject-crlf-scripts/">Reject batch scripts with Windows line endings</a> <span>Reject scripts containing carriage returns.</span></li>
<li><a href="/slurm-lua/reject-empty-script/">Reject batch scripts with no commands</a> <span>Reject scripts that contain only comments and blank lines.</span></li>
<li><a href="/slurm-lua/warn-late-sbatch-directives/">Warn about #SBATCH lines after the first command</a> <span>Tell the user when #SBATCH lines appear below the first command.</span></li>
<li><a href="/slurm-lua/block-patterns-in-script/">Block batch scripts containing banned patterns</a> <span>Reject scripts that match any entry in a list of Lua patterns, each with its own explanation.</span></li>
<li><a href="/slurm-lua/warn-mpirun-use-srun/">Suggest srun when a script calls mpirun</a> <span>Print a hint when the script launches MPI with mpirun or mpiexec on a cluster where srun is the supported launcher with proper binding and accounting.</span></li>
<li><a href="/slurm-lua/cap-script-size/">Cap the size of batch scripts</a> <span>Reject very large batch scripts, which usually have data pasted into them.</span></li>
<li><a href="/slurm-lua/reject-binary-script/">Reject binaries submitted as batch scripts</a> <span>Reject a compiled executable passed to sbatch in place of a script.</span></li>
<li><a href="/slurm-lua/warn-malformed-sbatch-lines/">Warn about mistyped #SBATCH directive lines</a> <span>Spot lines that were clearly meant as directives but will be treated as comments, such as '# SBATCH', '#sbatch' or '#SBATCH--time', and tell the user which line to fix.</span></li>
<li><a href="/slurm-lua/reject-pbs-only-scripts/">Reject scripts that only have #PBS directives</a> <span>Reject scripts carrying #PBS directives and no #SBATCH ones.</span></li>
<li><a href="/slurm-lua/inject-script-preamble/">Insert a site preamble into every batch script</a> <span>Add a line right after the shebang that sources a site profile, so every batch job starts with the same module setup and environment regardless of the user's dotfiles.</span></li>
<li><a href="/slurm-lua/block-secrets-in-script/">Reject batch scripts that contain credentials</a> <span>Reject scripts with what look like hard-coded keys or passwords.</span></li>
<li><a href="/slurm-lua/restrict-shebang-interpreters/">Allow only approved script interpreters</a> <span>Accept batch scripts only when their shebang names an approved interpreter.</span></li>
<li><a href="/slurm-lua/warn-no-launcher-in-multinode-script/">Warn when a multi-node script never calls srun</a> <span>Flag multi-node batch jobs whose script contains no srun, mpirun or mpiexec.</span></li>
<li><a href="/slurm-lua/block-placeholder-jobs/">Reject jobs that only sleep to hold resources</a> <span>Reject batch scripts whose only real command is a long sleep or an endless loop.</span></li>
<li><a href="/slurm-lua/block-crypto-miners/">Reject batch scripts that launch crypto miners</a> <span>Reject scripts naming well-known mining programs or pool protocols, and log the attempt with the user name.</span></li>
<li><a href="/slurm-lua/block-sbatch-wrap/">Block sbatch --wrap submissions</a> <span>Reject jobs created with sbatch --wrap.</span></li>
<li><a href="/slurm-lua/warn-hardcoded-tmp/">Warn about hard-coded /tmp paths in scripts</a> <span>Point out scripts that write to /tmp directly on clusters where each job gets its own scratch directory in TMPDIR.</span></li>
<li><a href="/slurm-lua/warn-self-resubmitting-scripts/">Flag batch scripts that resubmit themselves</a> <span>Note in the controller log, and remind the user, when a script calls sbatch on itself.</span></li>
<li><a href="/slurm-lua/warn-unlimited-core-dumps/">Warn when scripts enable unlimited core dumps</a> <span>Tell users whose scripts run 'ulimit -c unlimited' where core files will land and how large they can be, before a 500-rank crash fills their quota.</span></li>
<li><a href="/slurm-lua/suggest-set-e/">Suggest error handling in multi-step scripts</a> <span>Hint at 'set -e' when a bash script runs several commands with no error handling at all.</span></li>
<li><a href="/slurm-lua/block-login-node-paths/">Reject scripts that use login-node-only paths</a> <span>Reject scripts that refer to paths existing only on login nodes, such as a local software tree, and name the equivalent path that compute nodes can see.</span></li>
</ul></section>
<section class="script-group"><h3 id="io-paths"><a href="/slurm-lua/io-paths/">Output paths and working directories</a></h3><ul>
<li><a href="/slurm-lua/block-output-prefixes/">Block job output on forbidden filesystems</a> <span>Reject jobs whose stdout or stderr path sits under a forbidden prefix such as /tmp, /dev/shm or a read-only software tree, where the job would fail or fill node memory.</span></li>
<li><a href="/slurm-lua/block-workdir-prefixes/">Block jobs started from forbidden directories</a> <span>Reject jobs whose working directory is under a path that compute nodes do not share or must not write to, such as /tmp or /root on the login node.</span></li>
<li><a href="/slurm-lua/require-workdir-on-scratch/">Require jobs to run from scratch or project space</a> <span>Accept only jobs whose working directory is on one of the filesystems meant for job I/O.</span></li>
<li><a href="/slurm-lua/warn-output-without-jobid/">Warn when output file names lack the job id</a> <span>Remind users who set --output without %j that every run will overwrite the same file, which loses the log of the run they later need to debug.</span></li>
<li><a href="/slurm-lua/require-array-index-in-output/">Require %a in array job output names</a> <span>Reject array jobs whose --output pattern has neither %a nor %j.</span></li>
<li><a href="/slurm-lua/cap-output-path-length/">Cap the length of output file paths</a> <span>Reject stdout and stderr paths longer than the filesystem allows once patterns are expanded, so the job does not fail at start with a path-too-long error.</span></li>
<li><a href="/slurm-lua/reject-spaces-in-paths/">Reject working directories with spaces</a> <span>Reject jobs whose working directory or output path contains spaces.</span></li>
<li><a href="/slurm-lua/warn-workdir-in-home/">Warn when a job runs from the home directory</a> <span>Accept the job but tell the user that home directories are small and slow, and point them at scratch.</span></li>
<li><a href="/slurm-lua/block-workdir-in-others-home/">Block jobs started from another user's home</a> <span>Reject jobs whose working directory is inside a different user's home directory.</span></li>
<li><a href="/slurm-lua/reject-tilde-in-output-path/">Reject ~ in output paths</a> <span>Reject --output and --error values starting with ~.</span></li>
<li><a href="/slurm-lua/reject-shell-variables-in-output-path/">Reject shell variables in #SBATCH output paths</a> <span>Reject output paths containing a dollar sign.</span></li>
<li><a href="/slurm-lua/warn-unknown-filename-patterns/">Warn about unknown % patterns in output names</a> <span>Flag percent codes in --output and --error that Slurm does not define.</span></li>
<li><a href="/slurm-lua/warn-output-on-node-local-disk/">Warn when job output goes to node-local disk</a> <span>Tell the user when stdout is written under a node-local path.</span></li>
<li><a href="/slurm-lua/block-output-under-system-dirs/">Block job I/O paths under system directories</a> <span>Reject working directories and output paths under system locations such as /etc, /usr or /boot.</span></li>
<li><a href="/slurm-lua/require-stderr-separate-for-arrays/">Keep array stderr in per-task files</a> <span>Reject array jobs that set --error without a task index pattern while stdout has one.</span></li>
</ul></section>
<section class="script-group"><h3 id="naming-mail"><a href="/slurm-lua/naming-mail/">Job names, comments and mail</a></h3><ul>
<li><a href="/slurm-lua/require-job-name/">Require a meaningful job name</a> <span>Reject jobs with no name or with a throwaway name, so squeue and accounting reports show something a human can recognize.</span></li>
<li><a href="/slurm-lua/cap-job-name-length/">Cap the length of job names</a> <span>Reject job names longer than a limit.</span></li>
<li><a href="/slurm-lua/sanitize-job-name/">Replace awkward characters in job names</a> <span>Replace spaces, quotes and shell metacharacters in job names with underscores, so names are safe in file patterns (%x), CSV exports and monitoring queries.</span></li>
<li><a href="/slurm-lua/prefix-job-name-with-account/">Prefix job names with the account</a> <span>Prepend the charge account to each job name unless it is already there, so a plain squeue listing shows at a glance whose project each job belongs to.</span></li>
<li><a href="/slurm-lua/strip-mail-for-large-arrays/">Turn off email for large job arrays</a> <span>Clear mail notifications on arrays above a size threshold.</span></li>
<li><a href="/slurm-lua/restrict-mail-domains/">Allow job email only to approved domains</a> <span>Reject --mail-user addresses outside the organization's domains, so the cluster cannot be used to send mail to arbitrary external addresses.</span></li>
<li><a href="/slurm-lua/default-mail-domain/">Complete bare user names in --mail-user</a> <span>Append the site mail domain to --mail-user values that have no @, so notifications reach a real mailbox instead of bouncing off the controller's local MTA.</span></li>
<li><a href="/slurm-lua/default-mail-on-failure/">Send mail on failure when an address is given</a> <span>Turn on failure notifications for jobs that set --mail-user but no --mail-type.</span></li>
<li><a href="/slurm-lua/disable-job-mail/">Disable job email notifications</a> <span>Clear --mail-type on every submission for clusters with no outbound mail.</span></li>
<li><a href="/slurm-lua/validate-mail-address/">Validate --mail-user address syntax</a> <span>Reject --mail-user values that are not plausible addresses, catching trailing commas, spaces and shell variables before they generate bounces.</span></li>
<li><a href="/slurm-lua/cap-mail-recipients/">Limit the number of --mail-user recipients</a> <span>Cap how many addresses a job may notify.</span></li>
<li><a href="/slurm-lua/drop-begin-mail-for-short-jobs/">Skip start notifications for short jobs</a> <span>Remove the BEGIN notification from jobs shorter than a few minutes.</span></li>
<li><a href="/slurm-lua/require-comment/">Require a --comment on every job</a> <span>Reject jobs without a comment on clusters that use the comment field for a grant number or work description in usage reports.</span></li>
<li><a href="/slurm-lua/cap-comment-length/">Cap the length of job comments</a> <span>Truncate over-long --comment values.</span></li>
<li><a href="/slurm-lua/require-ticket-in-comment/">Require a ticket number for restricted partitions</a> <span>Accept jobs in selected partitions only when the comment carries a ticket reference, tying each use of scarce hardware to an approved request.</span></li>
<li><a href="/slurm-lua/block-mail-to-other-users/">Allow job email only to the submitting user</a> <span>Reject --mail-user values that name anyone but the submitter.</span></li>
<li><a href="/slurm-lua/strip-time-percent-mails/">Remove time-limit percentage notifications</a> <span>Drop the TIME_LIMIT_50, 80 and 90 notifications while keeping begin, end and fail.</span></li>
</ul></section>
<section class="script-group"><h3 id="features"><a href="/slurm-lua/features/">Constraints, features and node selection</a></h3><ul>
<li><a href="/slurm-lua/default-feature-by-partition/">Add a default node feature per partition</a> <span>AND a feature onto every job in a partition that gave no constraint of its own, for example to keep jobs on the current CPU generation unless they ask for something else.</span></li>
<li><a href="/slurm-lua/validate-feature-names/">Reject unknown node feature names</a> <span>Check every name in --constraint against the list of features defined on the cluster and reject typos, which would otherwise leave the job pending forever.</span></li>
<li><a href="/slurm-lua/default-cpu-architecture/">Pin jobs to the default CPU architecture</a> <span>On clusters with both x86_64 and aarch64 nodes, add the default architecture feature to jobs that name neither, so binaries do not land on the wrong instruction set.</span></li>
<li><a href="/slurm-lua/reject-complex-constraints/">Reject complex --constraint expressions</a> <span>Allow simple AND lists in --constraint and reject OR, counts and bracket syntax, which are expensive to schedule and easy to get subtly wrong.</span></li>
<li><a href="/slurm-lua/add-ib-feature-for-multinode/">Require InfiniBand nodes for multi-node jobs</a> <span>Add the InfiniBand feature to multi-node jobs so MPI work never lands on Ethernet-only nodes in a mixed partition.</span></li>
<li><a href="/slurm-lua/block-nodelist-requests/">Block --nodelist for ordinary users</a> <span>Reject --nodelist from non-administrators.</span></li>
<li><a href="/slurm-lua/cap-excluded-nodes/">Limit how many nodes a job may exclude</a> <span>Reject --exclude lists that name more than a few nodes or use wide ranges.</span></li>
<li><a href="/slurm-lua/cap-switch-wait/">Cap --switches count and wait time</a> <span>Limit how long a job may hold out for a tight switch layout.</span></li>
<li><a href="/slurm-lua/prefer-newer-nodes/">Prefer newer nodes with a soft constraint</a> <span>Set --prefer to the newest node generation for jobs that did not set it.</span></li>
<li><a href="/slurm-lua/feature-partition-conflicts/">Reject features that do not exist in the partition</a> <span>Check requested features against a table of which features each partition has and reject impossible pairs such as an a100 constraint in the CPU partition.</span></li>
<li><a href="/slurm-lua/translate-feature-aliases/">Translate old feature names to current ones</a> <span>Rewrite retired feature names in --constraint to their replacements, so scripts written for the previous hardware generation keep working after a refresh.</span></li>
<li><a href="/slurm-lua/exclusive-for-wide-jobs/">Make wide jobs exclusive automatically</a> <span>Set --exclusive on jobs at or above a node count.</span></li>
<li><a href="/slurm-lua/block-exclusive-small-jobs/">Reject --exclusive on small jobs</a> <span>Refuse --exclusive for jobs that ask for only a few CPUs.</span></li>
<li><a href="/slurm-lua/block-oversubscribe/">Reject --oversubscribe requests</a> <span>Refuse --oversubscribe.</span></li>
<li><a href="/slurm-lua/default-exclusive-user/">Share nodes only between one user's jobs</a> <span>Set --exclusive=user on every job that did not choose a sharing mode, so a node runs jobs from one user at a time.</span></li>
<li><a href="/slurm-lua/cap-nodelist-length/">Cap the size of --nodelist requests</a> <span>Allow --nodelist but limit how many nodes it may name, so benchmark runs on a specific node remain possible while hand-built 200-node lists do not.</span></li>
<li><a href="/slurm-lua/lowercase-constraints/">Lowercase feature names in --constraint</a> <span>Convert --constraint to lower case.</span></li>
</ul></section>
<section class="script-group"><h3 id="reservations-licenses"><a href="/slurm-lua/reservations-licenses/">Reservations and licenses</a></h3><ul>
<li><a href="/slurm-lua/validate-reservation-exists/">Reject jobs naming a reservation that does not exist</a> <span>Look the reservation name up in the controller's list and reject unknown names with the list of current ones.</span></li>
<li><a href="/slurm-lua/auto-join-user-reservation/">Put users into their reservation automatically</a> <span>When a running reservation lists the submitting user and the job names none, attach the job to it.</span></li>
<li><a href="/slurm-lua/warn-job-outlasts-reservation/">Warn when a job is longer than its reservation</a> <span>Tell the user when the job's time limit runs past the end of the reservation it names.</span></li>
<li><a href="/slurm-lua/partition-from-reservation/">Set the partition from the reservation</a> <span>When a job names a reservation but no partition, use the reservation's own partition.</span></li>
<li><a href="/slurm-lua/warn-upcoming-maintenance/">Warn when a job overlaps a maintenance reservation</a> <span>Compare the job's time limit with the start of the next maintenance reservation and tell the user when it cannot finish in time, along with the longest limit that would still fit.</span></li>
<li><a href="/slurm-lua/require-license-for-application/">Require a license request for licensed software</a> <span>Reject batch scripts that run a licensed application without a matching --licenses request, so Slurm can hold the job until a seat is free instead of letting it fail at start.</span></li>
<li><a href="/slurm-lua/validate-license-names/">Reject unknown license names</a> <span>Check --licenses against the names configured on the cluster and list the valid ones on a mismatch.</span></li>
<li><a href="/slurm-lua/cap-license-count/">Cap licenses requested per job</a> <span>Limit how many seats of any one license a single job may take, so one submission cannot hold the site's whole pool.</span></li>
<li><a href="/slurm-lua/add-filesystem-license/">Add a filesystem license to every job</a> <span>Attach a pseudo-license for the scratch filesystem to every job.</span></li>
<li><a href="/slurm-lua/filesystem-license-from-workdir/">Add a filesystem license based on the work directory</a> <span>Attach a pseudo-license for whichever filesystem the job runs from.</span></li>
<li><a href="/slurm-lua/block-reservation-for-batch-arrays/">Keep job arrays out of course reservations</a> <span>Reject job arrays submitted into training reservations.</span></li>
<li><a href="/slurm-lua/cap-job-size-in-reservation/">Cap job size inside shared reservations</a> <span>Limit CPUs and time for jobs in reservations shared by a group, such as a workshop, so every participant gets a turn.</span></li>
</ul></section>
<section class="script-group"><h3 id="environment"><a href="/slurm-lua/environment/">Job environment</a></h3><ul>
<li><a href="/slurm-lua/block-ld-preload/">Reject batch jobs submitted with LD_PRELOAD set</a> <span>Reject sbatch submissions whose environment carries LD_PRELOAD.</span></li>
<li><a href="/slurm-lua/default-omp-num-threads/">Set OMP_NUM_THREADS from --cpus-per-task</a> <span>Set OMP_NUM_THREADS in the batch environment to the job's CPUs per task when the user has not set it.</span></li>
<li><a href="/slurm-lua/warn-conda-base-env/">Warn when a job is submitted from conda base</a> <span>Tell users who submit with the conda base environment active that it will be inherited by the job, which commonly shadows site MPI and compiler modules.</span></li>
<li><a href="/slurm-lua/inject-site-environment/">Add site variables to every batch job</a> <span>Add a fixed set of site variables, such as the cluster name and scratch root, to the environment of every batch job so portable scripts can rely on them.</span></li>
<li><a href="/slurm-lua/warn-huge-environment/">Warn about very large submission environments</a> <span>Flag batch jobs submitted with an unusually large environment.</span></li>
<li><a href="/slurm-lua/warn-deprecated-modules/">Warn when deprecated modules are loaded at submit</a> <span>Check the modules loaded in the submitting shell against a list of deprecated ones and tell the user what to move to, before the old module is removed.</span></li>
<li><a href="/slurm-lua/warn-secrets-in-environment/">Warn about credentials in the submission environment</a> <span>Warn when well-known credential variables are present in the environment of a batch job.</span></li>
<li><a href="/slurm-lua/default-python-unbuffered/">Set PYTHONUNBUFFERED for batch jobs</a> <span>Set PYTHONUNBUFFERED=1 in batch environments that do not define it, so Python output reaches the job log as it is printed instead of when the buffer fills or the job dies.</span></li>
<li><a href="/slurm-lua/warn-home-mismatch/">Warn when HOME does not match the submitting user</a> <span>Flag batch jobs whose HOME variable points at another user's home directory, the usual sign of a submission made through su or sudo without a clean environment.</span></li>
<li><a href="/slurm-lua/default-apptainer-cache-dir/">Point the Apptainer cache at scratch</a> <span>Set APPTAINER_CACHEDIR for batch jobs that do not define it, so container layers are cached on scratch instead of filling the user's home quota.</span></li>
<li><a href="/slurm-lua/set-thread-library-limits/">Cap BLAS and MKL threads to the job's CPUs</a> <span>Set MKL_NUM_THREADS, OPENBLAS_NUM_THREADS and NUMEXPR_NUM_THREADS to the CPUs per task when they are unset.</span></li>
</ul></section>
<section class="script-group"><h3 id="users-access"><a href="/slurm-lua/users-access/">User and group access</a></h3><ul>
<li><a href="/slurm-lua/deny-user-list/">Reject submissions from users in a deny file</a> <span>Refuse jobs from users listed in a local file.</span></li>
<li><a href="/slurm-lua/allow-user-list/">Accept submissions only from an allow list</a> <span>Accept jobs only from users named in a local file, for early-access periods and acceptance testing.</span></li>
<li><a href="/slurm-lua/restrict-submit-hosts/">Accept jobs only from approved submit hosts</a> <span>Reject submissions that do not come from a login node, matched by host name pattern.</span></li>
<li><a href="/slurm-lua/block-root-jobs/">Block jobs submitted as root</a> <span>Reject jobs that would run as root unless they come from a listed partition.</span></li>
<li><a href="/slurm-lua/block-system-uids/">Block jobs from system accounts</a> <span>Reject jobs from low-numbered system uids such as daemons and service accounts.</span></li>
<li><a href="/slurm-lua/rate-limit-submissions/">Rate-limit job submissions per user</a> <span>Limit each user to a number of submissions per time window, counted in the plugin's memory.</span></li>
<li><a href="/slurm-lua/cap-queued-jobs-per-user/">Cap pending and running jobs per user</a> <span>Reject a submission when the user already has more than a set number of jobs in the queue, counted from the controller's job table.</span></li>
<li><a href="/slurm-lua/require-training-for-partition/">Require training before using a partition</a> <span>Let only users listed in a file submit to selected partitions, for example after they have completed GPU onboarding.</span></li>
<li><a href="/slurm-lua/block-users-over-quota/">Reject jobs from users over their storage quota</a> <span>Refuse submissions from users named in an over-quota file that a nightly storage report writes.</span></li>
<li><a href="/slurm-lua/restrict-partition-to-gids/">Restrict partitions by primary group id</a> <span>Allow submissions to selected partitions only from users whose primary group is listed.</span></li>
<li><a href="/slurm-lua/confine-guest-accounts/">Confine guest users to one partition</a> <span>Force jobs from guest or workshop logins, recognized by user name pattern, into a single partition with small limits regardless of what they request.</span></li>
<li><a href="/slurm-lua/cap-cpus-for-listed-users/">Apply per-user CPU caps from a table</a> <span>Limit CPUs per job for individual users named in a table.</span></li>
<li><a href="/slurm-lua/block-job-submission-from-jobs/">Block sbatch from inside running jobs</a> <span>Reject batch submissions made from compute nodes.</span></li>
</ul></section>
<section class="script-group"><h3 id="maintenance"><a href="/slurm-lua/maintenance/">Maintenance windows and time-of-day rules</a></h3><ul>
<li><a href="/slurm-lua/block-submissions-flag-file/">Close the queue with a flag file</a> <span>Reject all user submissions while a flag file exists, showing the file's contents as the reason.</span></li>
<li><a href="/slurm-lua/hold-submissions-flag-file/">Accept but hold jobs while a flag file exists</a> <span>While a flag file exists, accept submissions but place them on hold.</span></li>
<li><a href="/slurm-lua/defer-partition-to-night/">Defer jobs in a night partition until evening</a> <span>Set a start time of this evening on jobs submitted to the night partition during the day, so cheap off-peak work waits for the off-peak window without a separate reservation.</span></li>
<li><a href="/slurm-lua/defer-large-jobs-to-night/">Start large jobs only outside working hours</a> <span>Defer jobs above a CPU threshold to the evening when they are submitted during the working day, keeping daytime capacity for short interactive and test work.</span></li>
<li><a href="/slurm-lua/daytime-time-cap/">Apply a shorter time cap during working hours</a> <span>Cap time limits more tightly for jobs submitted during weekday working hours in selected partitions, so daytime turnaround stays quick.</span></li>
<li><a href="/slurm-lua/clamp-time-to-shutdown/">Shorten jobs to finish before a planned shutdown</a> <span>Reduce time limits so jobs end before a planned shutdown time set in the script, and tell the user.</span></li>
<li><a href="/slurm-lua/show-notice-from-file/">Show a site notice on every submission</a> <span>Print the contents of a small text file to each submitting user.</span></li>
<li><a href="/slurm-lua/close-partition-on-date/">Stop accepting jobs in a partition after a date</a> <span>Reject submissions to partitions that are being retired once their closing date has passed, and warn during the run-up.</span></li>
<li><a href="/slurm-lua/restrict-account-to-hours/">Limit an account to set hours of the day</a> <span>Accept jobs from selected accounts only during a daily window, such as a teaching account that should run during lab sessions and not compete with research overnight.</span></li>
<li><a href="/slurm-lua/warn-allocation-period-end/">Remind users before the allocation period ends</a> <span>In the last days before usage counters reset, remind each submitter of the date so they are not surprised when priorities and remaining hours change overnight.</span></li>
<li><a href="/slurm-lua/weekend-relaxed-time-cap/">Allow longer jobs at weekends</a> <span>Apply a normal time cap on weekdays and a longer one for jobs submitted from Friday evening to Sunday, when the machine is quieter and long runs disturb fewer people.</span></li>
</ul></section>
<section class="script-group"><h3 id="audit"><a href="/slurm-lua/audit/">Logging and audit</a></h3><ul>
<li><a href="/slurm-lua/log-every-submission/">Log one line per job submission</a> <span>Write a compact line to the slurmctld log for every submission: user, account, partition, size and time limit.</span></li>
<li><a href="/slurm-lua/log-job-modifications/">Log who changes which job fields</a> <span>Log every scontrol update that touches a job's time limit, partition, QOS, priority or nice, with the old and new values and the uid that made the change.</span></li>
<li><a href="/slurm-lua/tag-admin-comment-submit-host/">Record the submit host in the admin comment</a> <span>Store the submitting host and working directory in the job's admin comment, which is kept in accounting and cannot be edited by users.</span></li>
<li><a href="/slurm-lua/log-script-checksum/">Log a checksum of each batch script</a> <span>Compute a simple checksum of the batch script and log it with the job owner.</span></li>
<li><a href="/slurm-lua/log-gpu-requests/">Log every GPU request</a> <span>Write a log line for each job that requests GPUs, with the model, count, account and time limit.</span></li>
<li><a href="/slurm-lua/record-original-request/">Keep the original request in the admin comment</a> <span>Save the time limit, partition and QOS the user actually asked for in the admin comment before other rules rewrite them.</span></li>
<li><a href="/slurm-lua/log-submissions-to-jsonl/">Append submissions to a JSON lines file</a> <span>Append one JSON object per submission to a local file for ingestion by a log shipper.</span></li>
<li><a href="/slurm-lua/log-large-requests/">Log unusually large job requests</a> <span>Log a warning line whenever a submission exceeds CPU, node or GPU thresholds, so operators see big requests arrive without watching the queue.</span></li>
<li><a href="/slurm-lua/submission-counters/">Count submissions per user and log totals</a> <span>Keep an in-memory count of submissions per user and write the totals to the log every so many submissions.</span></li>
<li><a href="/slurm-lua/debug-dump-job-desc/">Dump the job request to the log for debugging</a> <span>Log the commonly used job_desc fields for submissions from selected users.</span></li>
<li><a href="/slurm-lua/stamp-policy-version/">Stamp the policy version on every job</a> <span>Append the version of your job_submit policy to each job's admin comment.</span></li>
<li><a href="/slurm-lua/log-interactive-sessions/">Log interactive session requests</a> <span>Log each salloc or srun allocation request with its size and time limit, giving a record of interactive demand that batch-oriented reports usually miss.</span></li>
</ul></section>
<section class="script-group"><h3 id="special-flags"><a href="/slurm-lua/special-flags/">Containers, burst buffers and special flags</a></h3><ul>
<li><a href="/slurm-lua/block-reboot-flag/">Block --reboot for ordinary users</a> <span>Reject --reboot from non-administrators.</span></li>
<li><a href="/slurm-lua/restrict-container-paths/">Allow OCI container bundles only from approved paths</a> <span>Accept --container only when the bundle path is under an approved directory.</span></li>
<li><a href="/slurm-lua/block-burst-buffer-requests/">Restrict burst buffer requests to approved accounts</a> <span>Reject burst buffer directives from accounts that have not been granted access to the fast storage tier.</span></li>
<li><a href="/slurm-lua/block-clusters-option/">Block --clusters on single-cluster sites</a> <span>Reject --clusters (-M).</span></li>
<li><a href="/slurm-lua/block-delay-boot/">Block --delay-boot requests</a> <span>Reject --delay-boot, which controls when nodes may be rebooted to satisfy a feature request, on clusters that do not use node feature reboots.</span></li>
<li><a href="/slurm-lua/block-network-option/">Block the --network option</a> <span>Reject --network, which passes options to the switch plugin.</span></li>
<li><a href="/slurm-lua/restrict-scrontab-jobs/">Keep scrontab jobs small and short</a> <span>Apply size and time limits to jobs created by scrontab.</span></li>
<li><a href="/slurm-lua/block-het-jobs/">Block heterogeneous jobs</a> <span>Reject heterogeneous job submissions on clusters that do not support them operationally, with a pointer to the usual alternative.</span></li>
<li><a href="/slurm-lua/default-no-requeue/">Make jobs non-requeueable unless asked</a> <span>Set --no-requeue on jobs that did not choose, on clusters where JobRequeue=1 is configured for the sake of a few workflows.</span></li>
<li><a href="/slurm-lua/block-immediate-option/">Block --immediate on batch partitions</a> <span>Reject --immediate outside the interactive partition.</span></li>
<li><a href="/slurm-lua/block-acctg-freq/">Block user changes to accounting sample rates</a> <span>Reject --acctg-freq.</span></li>
<li><a href="/slurm-lua/cap-het-job-components/">Limit the number of heterogeneous job components</a> <span>Allow heterogeneous jobs but cap how many components one may have.</span></li>
<li><a href="/slurm-lua/block-mcs-label/">Block user-supplied MCS labels</a> <span>Reject --mcs-label from users on clusters where multi-category security labels are assigned by the site, so a job cannot place itself in another group's isolation domain.</span></li>
</ul></section>
<section class="script-group"><h3 id="cli-defaults"><a href="/slurm-lua/cli-defaults/">cli_filter: client-side defaults</a></h3><ul>
<li><a href="/slurm-lua/cli-default-hint-nomultithread/">Default --hint=nomultithread in the Slurm client</a> <span>Set --hint=nomultithread as the client default so tasks get whole physical cores unless the user passes a different --hint.</span></li>
<li><a href="/slurm-lua/cli-default-time/">Default --time in the Slurm client</a> <span>Give every submission a short default time limit on the client side.</span></li>
<li><a href="/slurm-lua/cli-default-mem-per-cpu/">Default --mem-per-cpu in the Slurm client</a> <span>Set a default memory per CPU in sbatch, salloc and srun, visible to the user with -v, instead of relying on DefMemPerCPU in slurm.conf.</span></li>
<li><a href="/slurm-lua/cli-default-partition-from-env/">Take the default partition from an environment variable</a> <span>Use a site environment variable as the default partition, so login nodes or module files can steer users to different partitions without editing slurm.conf.</span></li>
<li><a href="/slurm-lua/cli-default-account-from-file/">Read the default account from a per-user file</a> <span>Set the default account from a one-line file in the user's home directory, letting people switch their default project without asking an administrator to change the association.</span></li>
<li><a href="/slurm-lua/cli-default-output-pattern/">Default sbatch output file name pattern</a> <span>Change the default sbatch output name from slurm-%j.out to a pattern that includes the job name, so a directory of logs is readable at a glance.</span></li>
<li><a href="/slurm-lua/cli-default-gres-flags/">Default --gres-flags=enforce-binding in the client</a> <span>Make enforce-binding the client default so GPU jobs get CPUs on the same socket as their GPUs unless the user explicitly asks for disable-binding.</span></li>
<li><a href="/slurm-lua/cli-default-cpu-bind/">Default srun CPU binding to cores</a> <span>Set --cpu-bind=cores as the srun default, for clusters whose TaskPluginParam leaves binding off and whose users then wonder why MPI ranks wander between cores.</span></li>
<li><a href="/slurm-lua/cli-default-mpi-type/">Default srun --mpi plugin</a> <span>Set the default --mpi type for srun on the client, for example pmix, so users of several MPI stacks do not each need MpiDefault to match their library.</span></li>
<li><a href="/slurm-lua/cli-default-signal-before-timeout/">Send batch jobs a signal before the time limit</a> <span>Default sbatch to --signal=B:USR1@120 so the batch shell gets SIGUSR1 two minutes before the time limit.</span></li>
<li><a href="/slurm-lua/cli-default-kill-on-bad-exit/">Default srun --kill-on-bad-exit</a> <span>Make srun terminate the whole step as soon as any task exits non-zero.</span></li>
<li><a href="/slurm-lua/cli-default-threads-per-core/">Default --threads-per-core=1 in the client</a> <span>Default every request to one thread per core on hyperthreaded clusters.</span></li>
<li><a href="/slurm-lua/cli-default-distribution/">Default task distribution for srun</a> <span>Set a default --distribution for srun so ranks are laid out block-wise across nodes and cyclically across sockets, which suits most MPI codes better than the built-in default.</span></li>
<li><a href="/slurm-lua/cli-default-mem-bind/">Default srun memory binding to local</a> <span>Default --mem-bind=local for srun so each task allocates memory on its own NUMA node, avoiding slow remote-node memory access on multi-socket machines.</span></li>
<li><a href="/slurm-lua/cli-default-interactive-time/">Short default time for salloc and srun</a> <span>Give interactive commands a short default time limit while leaving sbatch to the partition default.</span></li>
<li><a href="/slurm-lua/cli-default-qos-by-login-host/">Default QOS from the login host name</a> <span>Pick the default QOS from the host the command runs on, for sites where teaching and research users log in to different nodes.</span></li>
</ul></section>
<section class="script-group"><h3 id="cli-validation"><a href="/slurm-lua/cli-validation/">cli_filter: client-side validation</a></h3><ul>
<li><a href="/slurm-lua/cli-require-time/">Require --time in the Slurm client</a> <span>Stop sbatch, salloc and srun in the user's terminal when no time limit was given, before the request reaches the controller.</span></li>
<li><a href="/slurm-lua/cli-require-account/">Require --account in the Slurm client</a> <span>Refuse to submit without -A, with the error printed by the client.</span></li>
<li><a href="/slurm-lua/cli-block-wrap/">Block sbatch --wrap in the client</a> <span>Reject sbatch --wrap at the command line, so one-liner jobs that leave no script behind never get submitted.</span></li>
<li><a href="/slurm-lua/cli-require-partition-for-gpus/">Require a partition when requesting GPUs</a> <span>Catch GPU requests that name no partition, in the client, and tell the user which partition has GPUs.</span></li>
<li><a href="/slurm-lua/cli-block-srun-outside-allocation/">Block bare srun on login nodes</a> <span>Reject srun when it is run outside an allocation, pointing the user to salloc or sbatch.</span></li>
<li><a href="/slurm-lua/cli-block-sbatch-inside-job/">Block sbatch from inside a running job</a> <span>Refuse sbatch when it is invoked from within a job, unless the user sets an override variable.</span></li>
<li><a href="/slurm-lua/cli-block-scripts-from-tmp/">Refuse batch scripts stored in /tmp</a> <span>Reject sbatch when the script path is under /tmp or another node-local directory.</span></li>
<li><a href="/slurm-lua/cli-block-ld-preload/">Refuse to submit with LD_PRELOAD set</a> <span>Stop submission in the client when LD_PRELOAD is set in the calling shell.</span></li>
<li><a href="/slurm-lua/cli-limit-array-size/">Limit job array size in the client</a> <span>Check --array in sbatch against a maximum range and fail fast with a clear message, without a round trip to the controller.</span></li>
<li><a href="/slurm-lua/cli-block-nodelist/">Block --nodelist in the client</a> <span>Reject -w/--nodelist in sbatch and salloc at the command line.</span></li>
<li><a href="/slurm-lua/cli-require-job-name/">Require --job-name for sbatch</a> <span>Make sbatch fail when no job name is given on the command line or in the script, so jobs are not all named after a generic run.sh.</span></li>
<li><a href="/slurm-lua/cli-cap-interactive-gpus/">Cap GPUs for salloc and srun in the client</a> <span>Limit interactive GPU requests in the client, with the message shown right at the prompt where the user typed the command.</span></li>
<li><a href="/slurm-lua/cli-validate-partition-names/">Check partition names in the client</a> <span>Compare -p against the list of partitions and suggest the closest match for a near miss, so a typo is corrected at the prompt.</span></li>
<li><a href="/slurm-lua/cli-block-x11-for-batch/">Reject --x11 on sbatch</a> <span>Reject X11 forwarding on batch jobs, where there is no display to forward to and the job fails at start with a cryptic message.</span></li>
<li><a href="/slurm-lua/cli-block-root/">Refuse to submit jobs as root</a> <span>Stop sbatch, salloc and srun when the calling user is root, unless an override variable is set.</span></li>
<li><a href="/slurm-lua/cli-block-submit-from-home/">Refuse sbatch from the top of the home directory</a> <span>Reject sbatch when the current directory is the user's home directory itself, which fills with hundreds of slurm-*.out files.</span></li>
<li><a href="/slurm-lua/cli-cap-interactive-tasks/">Cap task count for interactive commands</a> <span>Reject large --ntasks values on salloc and on srun outside an allocation, directing the user to sbatch for work of that size.</span></li>
<li><a href="/slurm-lua/cli-block-oversubscribe/">Reject --oversubscribe in the client</a> <span>Refuse -s/--oversubscribe at the command line, with an explanation, on clusters that do not allow jobs to share allocated cores.</span></li>
<li><a href="/slurm-lua/cli-validate-constraint-names/">Check --constraint feature names in the client</a> <span>Validate feature names in --constraint against the site's list while the user is still at the prompt, listing the valid names on a typo.</span></li>
<li><a href="/slurm-lua/cli-block-exclusive-interactive/">Reject --exclusive on interactive commands</a> <span>Refuse --exclusive for salloc and for srun outside a job, so interactive shells cannot hold whole nodes.</span></li>
<li><a href="/slurm-lua/cli-require-mem/">Require a memory option in the client</a> <span>Fail sbatch and salloc at the prompt when none of --mem, --mem-per-cpu or --mem-per-gpu is given.</span></li>
<li><a href="/slurm-lua/cli-reject-mem-without-unit/">Catch tiny --mem values missing a unit</a> <span>Reject --mem and --mem-per-cpu values that are small bare numbers, such as --mem=16.</span></li>
</ul></section>
<section class="script-group"><h3 id="cli-guidance"><a href="/slurm-lua/cli-guidance/">cli_filter: hints and logging</a></h3><ul>
<li><a href="/slurm-lua/cli-log-submission/">Print the job id and a status command after submit</a> <span>After a successful submission, print the job id with the exact squeue and scancel commands for it.</span></li>
<li><a href="/slurm-lua/cli-warn-pty-long-time/">Warn about long interactive pty sessions</a> <span>Print advice when srun --pty is combined with a time limit over an hour.</span></li>
<li><a href="/slurm-lua/cli-warn-time-as-minutes/">Explain bare-number --time values</a> <span>When --time is a bare number, tell the user it was read as minutes and show the equivalent in days and hours.</span></li>
<li><a href="/slurm-lua/cli-record-submission-history/">Keep a per-user history of submissions</a> <span>Append each submission to a history file in the user's home directory: time, job id, command type, directory and script.</span></li>
<li><a href="/slurm-lua/cli-show-core-hours/">Show the core-hours a job could consume</a> <span>Before submitting, print the maximum core-hours the request could use, from tasks, CPUs per task and time limit.</span></li>
<li><a href="/slurm-lua/cli-show-notice/">Show a site notice in the client before submit</a> <span>Print the first lines of a notice file each time a user runs sbatch or salloc.</span></li>
<li><a href="/slurm-lua/cli-debug-dump-options/">Dump client options as JSON on demand</a> <span>When a debug environment variable is set, print every option the client is about to send, as JSON.</span></li>
<li><a href="/slurm-lua/cli-warn-gpu-without-cpus/">Warn about GPU jobs with a single CPU</a> <span>Point out GPU requests that leave the CPU count at one.</span></li>
<li><a href="/slurm-lua/cli-write-job-id-file/">Write the new job id to a file</a> <span>After submission, write the job id to the file named in an environment variable.</span></li>
<li><a href="/slurm-lua/cli-suggest-gpus-option/">Suggest --gpus instead of --gres=gpu</a> <span>Tell users who write --gres=gpu:N about the newer --gpus family of options, which also enable --cpus-per-gpu and --mem-per-gpu.</span></li>
<li><a href="/slurm-lua/cli-warn-large-request/">Ask users to double-check very large requests</a> <span>Print a prominent note when the node or task count is far above typical, so a stray zero is noticed before the job sits at the top of the queue.</span></li>
<li><a href="/slurm-lua/cli-warn-no-output-dir/">Remind users that output directories are not created</a> <span>When --output names a subdirectory, remind the user that Slurm does not create it.</span></li>
<li><a href="/slurm-lua/cli-syslog-submissions/">Send a syslog line for every client submission</a> <span>Log each successful submission to the login node's syslog with user, job id and command type.</span></li>
</ul></section>
<section class="script-group"><h3 id="jobcomp"><a href="/slurm-lua/jobcomp/">Job completion records</a></h3><ul>
<li><a href="/slurm-lua/jobcomp-text-log/">Write a one-line text record per finished job</a> <span>Append a readable one-line record for each finished job to a local file: id, user, account, partition, state, elapsed time, CPUs and node list.</span></li>
<li><a href="/slurm-lua/jobcomp-jsonl/">Write finished jobs as JSON lines</a> <span>Append one JSON object per finished job to a local file for a log shipper such as Filebeat or Vector to pick up.</span></li>
<li><a href="/slurm-lua/jobcomp-csv/">Write finished jobs to a CSV file</a> <span>Append a CSV row per finished job, with a header when the file is new.</span></li>
<li><a href="/slurm-lua/jobcomp-failed-jobs-log/">Log only jobs that did not complete cleanly</a> <span>Record failed, timed out, out-of-memory and node-failure jobs in their own file with the exit code and reason.</span></li>
<li><a href="/slurm-lua/jobcomp-oom-log/">Keep a list of out-of-memory jobs</a> <span>Append every job that ended in OUT_OF_MEMORY to a file with its memory allocation, so repeat offenders and under-sized defaults stand out.</span></li>
<li><a href="/slurm-lua/jobcomp-timeout-report/">Log jobs killed at their time limit</a> <span>Record each job that hit its time limit, with the limit it had.</span></li>
<li><a href="/slurm-lua/jobcomp-short-job-detector/">Detect floods of very short jobs</a> <span>Count jobs per user that ran for less than a minute and log a warning at each multiple of a threshold.</span></li>
<li><a href="/slurm-lua/jobcomp-node-fail-tracker/">Track which nodes failed under jobs</a> <span>Append the node list of every job that ended in NODE_FAIL or BOOT_FAIL to a file.</span></li>
<li><a href="/slurm-lua/jobcomp-gpu-hours-ledger/">Keep a GPU-hours ledger by account</a> <span>Append GPU-hours for each finished GPU job to a ledger file, keyed by account and user.</span></li>
<li><a href="/slurm-lua/jobcomp-core-hours-daily/">Write core-hours per account to daily files</a> <span>Append core-hours for each finished job to a file named for the day, one line per job.</span></li>
<li><a href="/slurm-lua/jobcomp-walltime-accuracy/">Log how much of the time limit each job used</a> <span>Log jobs that used only a small fraction of their requested walltime.</span></li>
<li><a href="/slurm-lua/jobcomp-tag-admin-comment/">Add wait and run time to the admin comment</a> <span>Write queue wait and run time into each finished job's admin comment, where it is stored with the accounting record and shows up in sacct without any extra tooling.</span></li>
<li><a href="/slurm-lua/jobcomp-queue-wait-log/">Log queue wait time per job</a> <span>Append queue wait time for every started job, with partition and QOS.</span></li>
<li><a href="/slurm-lua/jobcomp-spool-failure-notices/">Spool failed-job notices for an external mailer</a> <span>Drop a small file per failed job into a spool directory for a separate service to turn into a ticket, chat message or email.</span></li>
<li><a href="/slurm-lua/jobcomp-requeue-counter/">Flag jobs that keep getting requeued</a> <span>Log a warning when a job finishes a run with a high restart count.</span></li>
<li><a href="/slurm-lua/jobcomp-prometheus-textfile/">Export job completion counters for Prometheus</a> <span>Keep per-state job counters in memory and rewrite a node_exporter textfile at intervals.</span></li>
<li><a href="/slurm-lua/jobcomp-user-failure-streak/">Warn about users with a streak of failed jobs</a> <span>Track consecutive failures per user in memory and log once when a streak reaches a threshold.</span></li>
<li><a href="/slurm-lua/jobcomp-large-job-log/">Log the completion of large jobs</a> <span>Write a log line whenever a job above a node or GPU threshold finishes, with its state and run time.</span></li>
<li><a href="/slurm-lua/jobcomp-start-events/">Log job start events</a> <span>Log a line when each job starts, using the optional job start event.</span></li>
<li><a href="/slurm-lua/jobcomp-hold-release-audit/">Audit job hold and release events</a> <span>Record every hold and release with the job's owner and the state reason, giving an audit trail of who is holding what and why.</span></li>
</ul></section>
<section class="script-group"><h3 id="burst-buffer"><a href="/slurm-lua/burst-buffer/">Burst buffer plugin scripts</a></h3><ul>
<li><a href="/slurm-lua/bb-per-job-scratch/">Per-job directory on a fast shared filesystem</a> <span>Create a private directory for each job on a fast shared filesystem when the job asks for it with a #BB_LUA line, export its path to the job, and remove it when the job is torn down.</span></li>
<li><a href="/slurm-lua/bb-validate-directives/">Validate #BB_LUA directives at submit time</a> <span>Check the burst buffer lines in a job script when it is submitted and reject unknown verbs or missing arguments with a readable message, before the job ever queues.</span></li>
<li><a href="/slurm-lua/bb-stage-in-copy/">Stage input data in before a job starts</a> <span>Copy input data named in '#BB_LUA stage_in SRC DST' lines to fast storage before the job starts.</span></li>
<li><a href="/slurm-lua/bb-stage-out-copy/">Stage results out after a job ends</a> <span>Copy results from fast storage back to project space after the job finishes, driven by '#BB_LUA stage_out SRC DST' lines.</span></li>
<li><a href="/slurm-lua/bb-pools-from-df/">Report burst buffer pool size from df</a> <span>Build the pool description Slurm asks for from the real free space of the fast filesystem, instead of a hard-coded number that drifts away from reality.</span></li>
<li><a href="/slurm-lua/bb-status-report/">Answer scontrol show bbstat with usage per job</a> <span>Implement the status hook so that 'scontrol show bbstat' prints the size of each job's directory on the fast tier.</span></li>
<li><a href="/slurm-lua/bb-log-all-stages/">Log every burst buffer stage with its arguments</a> <span>A skeleton burst_buffer.lua that implements every required function, logs each call with its arguments and returns success.</span></li>
</ul></section>
<section class="script-group"><h3 id="prolog"><a href="/slurm-lua/prolog/">Prolog programs</a></h3><ul>
<li><a href="/slurm-lua/prolog-create-job-scratch/">Create a per-job scratch directory in the Prolog</a> <span>Create a private scratch directory for the job on the node's local disk, owned by the job user, before the job starts.</span></li>
<li><a href="/slurm-lua/prolog-check-gpu-health/">Check GPU health before each job</a> <span>Query nvidia-smi before a GPU job starts and drain the node if a GPU has fallen off the bus or reports uncorrected ECC errors, so the job is requeued elsewhere instead of failing.</span></li>
<li><a href="/slurm-lua/prolog-check-mounts/">Verify required filesystems before each job</a> <span>Check that the shared filesystems a job needs are mounted on the node before it starts.</span></li>
<li><a href="/slurm-lua/prolog-drop-caches/">Drop the page cache before each job</a> <span>Flush the page cache, dentries and inodes before a job starts on a whole-node allocation, so timings do not depend on what the previous job left in memory.</span></li>
<li><a href="/slurm-lua/prolog-check-free-memory/">Check available memory before each job</a> <span>Compare MemAvailable with a floor before starting a job.</span></li>
<li><a href="/slurm-lua/prolog-check-foreign-processes/">Refuse to start on nodes with stray user processes</a> <span>Before an exclusive job starts, look for processes owned by ordinary users other than the job owner.</span></li>
<li><a href="/slurm-lua/prolog-set-cpu-governor/">Set the CPU governor to performance for each job</a> <span>Switch the CPU frequency governor to performance when a job starts on a node, for clusters that let idle nodes drop to powersave.</span></li>
<li><a href="/slurm-lua/prolog-gpu-exclusive-process-mode/">Put a job's GPUs in exclusive-process mode</a> <span>Set the compute mode of the GPUs allocated to the job to EXCLUSIVE_PROCESS, so a second process cannot silently share a GPU and halve everyone's throughput.</span></li>
<li><a href="/slurm-lua/prolog-log-job-start/">Log job starts on the compute node</a> <span>Write a syslog line on the node when a job starts there, with user, job id and allocated GPUs.</span></li>
<li><a href="/slurm-lua/prolog-check-local-disk/">Check local disk space before each job</a> <span>Make sure the node's local scratch filesystem has free space before a job starts, and drain the node if it is nearly full.</span></li>
<li><a href="/slurm-lua/prolog-check-time-sync/">Check clock synchronization before each job</a> <span>Verify with chronyc that the node's clock is synchronized before running a job.</span></li>
<li><a href="/slurm-lua/prolog-check-ib-link/">Check the InfiniBand link before each job</a> <span>Confirm the node's InfiniBand port is Active and at the expected rate before a job starts.</span></li>
</ul></section>
<section class="script-group"><h3 id="epilog"><a href="/slurm-lua/epilog/">Epilog programs</a></h3><ul>
<li><a href="/slurm-lua/epilog-remove-job-scratch/">Remove the per-job scratch directory in the Epilog</a> <span>Delete the job's private directory on node-local scratch when the job ends.</span></li>
<li><a href="/slurm-lua/epilog-kill-user-processes/">Kill leftover processes when a user's last job ends</a> <span>When a job ends, kill any processes the user still has on the node, but only if they have no other job running there.</span></li>
<li><a href="/slurm-lua/epilog-clean-tmp/">Remove a user's files from /tmp after their last job</a> <span>Delete files owned by the job user from /tmp and /var/tmp once they have no other job on the node.</span></li>
<li><a href="/slurm-lua/epilog-clean-dev-shm/">Clear a user's /dev/shm files after their last job</a> <span>Remove the user's files from /dev/shm when their last job on the node ends.</span></li>
<li><a href="/slurm-lua/epilog-clean-sysv-ipc/">Remove leftover SysV IPC objects after a job</a> <span>Delete System V shared memory segments and semaphores still owned by the user after their last job on the node.</span></li>
<li><a href="/slurm-lua/epilog-drop-caches/">Drop the page cache after each exclusive job</a> <span>Flush the page cache after a whole-node job ends, so the next job starts with memory and NUMA balance in a known state.</span></li>
<li><a href="/slurm-lua/epilog-gpu-leftover-check/">Find GPU processes left behind after a job</a> <span>After a GPU job ends, check that nothing is still running on its GPUs.</span></li>
<li><a href="/slurm-lua/epilog-log-oom-kills/">Record kernel OOM kills that happened during a job</a> <span>Scan the kernel log for out-of-memory kills since the job started and write them to syslog with the job id, so support can tell a user exactly which process was killed.</span></li>
<li><a href="/slurm-lua/epilog-log-job-end/">Log job ends on the compute node</a> <span>Write a syslog line on the node when a job ends there.</span></li>
<li><a href="/slurm-lua/epilog-reset-gpu-settings/">Reset GPU compute mode and power limits after a job</a> <span>Return the job's GPUs to default compute mode and clear any application clock settings when the job ends, undoing what a Prolog or the user changed.</span></li>
<li><a href="/slurm-lua/epilog-unmount-fuse/">Unmount FUSE filesystems a job left behind</a> <span>Lazily unmount FUSE mounts owned by the job user, such as sshfs or container overlays, when their last job on the node ends.</span></li>
<li><a href="/slurm-lua/epilog-drain-on-full-disk/">Drain the node if local disk is full after a job</a> <span>Check local scratch after each job and drain the node when it is nearly full, so the next job is not started on a node that cannot write temporary files.</span></li>
<li><a href="/slurm-lua/epilog-restore-cpu-governor/">Return the CPU governor to powersave after a job</a> <span>Switch the CPU governor back to an energy-saving setting when the last job leaves the node.</span></li>
</ul></section>
<section class="script-group"><h3 id="controller-hooks"><a href="/slurm-lua/controller-hooks/">Controller prolog and epilog</a></h3><ul>
<li><a href="/slurm-lua/prologslurmctld-log-start/">Log every job start from the controller</a> <span>Append a line to a controller-side log each time a job is about to start, with its nodes, partition and account.</span></li>
<li><a href="/slurm-lua/prologslurmctld-create-shared-scratch/">Create a per-job directory on shared scratch</a> <span>Create a job directory on the shared scratch filesystem from the controller before the job starts, so a multi-node job sees the same path on every node from its first line.</span></li>
<li><a href="/slurm-lua/prologslurmctld-check-license-server/">Check the license server before starting licensed jobs</a> <span>For jobs that hold a Slurm license, confirm the real license server answers before the job starts.</span></li>
<li><a href="/slurm-lua/epilogslurmctld-log-end/">Log every job end from the controller</a> <span>Append a line per finished job to a controller-side log with its exit code.</span></li>
<li><a href="/slurm-lua/epilogslurmctld-remove-shared-scratch/">Remove the per-job shared scratch directory</a> <span>Delete the job's directory on shared scratch from the controller once the job has ended.</span></li>
<li><a href="/slurm-lua/epilogslurmctld-notify-webhook/">Post failed jobs to a chat webhook</a> <span>Send a short message to a chat webhook when a job in a watched partition ends with a non-zero exit code.</span></li>
<li><a href="/slurm-lua/epilogslurmctld-archive-job-script/">Archive each batch script when the job ends</a> <span>Save the batch script of every finished job into a dated archive directory using scontrol write batch_script.</span></li>
</ul></section>
<section class="script-group"><h3 id="task-hooks"><a href="/slurm-lua/task-hooks/">Task and srun prolog and epilog</a></h3><ul>
<li><a href="/slurm-lua/taskprolog-set-tmpdir/">Point TMPDIR at the job's scratch directory</a> <span>Export TMPDIR for every task so temporary files go to the job's private scratch directory instead of the shared /tmp.</span></li>
<li><a href="/slurm-lua/taskprolog-omp-threads/">Export OMP_NUM_THREADS from the task's CPU count</a> <span>Set OMP_NUM_THREADS to the CPUs allocated to each task when the user has not set it, so threaded programs match their allocation by default.</span></li>
<li><a href="/slurm-lua/taskprolog-cuda-cache-path/">Move the CUDA and framework caches to scratch</a> <span>For GPU tasks, export cache locations for the CUDA JIT, PyTorch and Hugging Face under the user's scratch space, keeping many gigabytes of cache out of home directories.</span></li>
<li><a href="/slurm-lua/taskprolog-job-banner/">Print a job banner at the top of the output</a> <span>Print a short header into the job's output from the first task of the batch step: job id, nodes, CPUs and start time.</span></li>
<li><a href="/slurm-lua/taskprolog-unset-proxy/">Unset proxy variables inside jobs</a> <span>Remove http_proxy and related variables from every task's environment on clusters where compute nodes reach the network directly and a login-node proxy setting only breaks things.</span></li>
<li><a href="/slurm-lua/taskprolog-scratch-variable/">Export a SCRATCH variable for each job</a> <span>Export SCRATCH and JOB_SCRATCH pointing at the user's shared scratch space and a per-job subdirectory, so scripts can be written without hard-coded paths.</span></li>
<li><a href="/slurm-lua/taskprolog-print-binding/">Show each task's CPU binding in the job output</a> <span>Print the CPU list each task is bound to at the top of the output when a debug variable is set.</span></li>
<li><a href="/slurm-lua/taskepilog-clean-task-files/">Remove per-task temporary files after each task</a> <span>Delete temporary files a task created under a per-task name in the job's scratch directory when the task ends, so long multi-step jobs do not accumulate them.</span></li>
<li><a href="/slurm-lua/srunprolog-log-step/">Log each srun step launch on the submit host</a> <span>Write a syslog line on the host where srun runs each time a step is launched, with job and step ids.</span></li>
</ul></section>
<section class="script-group"><h3 id="health-checks"><a href="/slurm-lua/health-checks/">Node health checks</a></h3><ul>
<li><a href="/slurm-lua/healthcheck-filesystems/">Health check: required filesystems are mounted</a> <span>Drain the node when a required filesystem is missing from /proc/mounts or is mounted read-only when it should be writable.</span></li>
<li><a href="/slurm-lua/healthcheck-disk-space/">Health check: local disk space and inodes</a> <span>Drain the node when any listed local filesystem is above its usage threshold, by space or by inodes.</span></li>
<li><a href="/slurm-lua/healthcheck-memory-size/">Health check: installed memory matches expectation</a> <span>Drain the node when MemTotal is below what the node should have.</span></li>
<li><a href="/slurm-lua/healthcheck-gpu-count/">Health check: all GPUs are visible</a> <span>Drain the node when nvidia-smi sees fewer GPUs than the node has.</span></li>
<li><a href="/slurm-lua/healthcheck-gpu-errors/">Health check: GPU ECC and retired pages</a> <span>Drain the node when a GPU reports uncorrected ECC errors or has pages pending retirement, both signs that the card needs a reset or replacement before it corrupts a job.</span></li>
<li><a href="/slurm-lua/healthcheck-ib-link/">Health check: InfiniBand port state and rate</a> <span>Drain the node when its InfiniBand port is not Active or has negotiated below the expected rate, reading the values from sysfs so no extra tools are needed.</span></li>
<li><a href="/slurm-lua/healthcheck-time-sync/">Health check: clock is synchronized</a> <span>Drain the node when chrony reports the clock unsynchronized or off by more than a threshold.</span></li>
<li><a href="/slurm-lua/healthcheck-idle-load/">Health check: high load on a node with no jobs</a> <span>Drain a node that shows a high load average while Slurm has no job running on it.</span></li>
<li><a href="/slurm-lua/healthcheck-swap-usage/">Health check: swap usage</a> <span>Drain the node when swap usage is above a threshold.</span></li>
<li><a href="/slurm-lua/healthcheck-cpu-count/">Health check: all CPUs are online</a> <span>Drain the node when the number of online CPUs is lower than expected.</span></li>
<li><a href="/slurm-lua/healthcheck-temperature/">Health check: CPU temperature</a> <span>Drain the node when any thermal zone reports a temperature above a threshold, before thermal throttling silently halves the node's performance or the BMC powers it off.</span></li>
<li><a href="/slurm-lua/healthcheck-services/">Health check: required system services are running</a> <span>Drain the node when a service jobs depend on is not active: munge, the identity daemon, the parallel filesystem client or anything else you list.</span></li>
<li><a href="/slurm-lua/healthcheck-edac-errors/">Health check: uncorrectable memory errors</a> <span>Drain the node when the kernel's EDAC counters show uncorrectable memory errors, or correctable errors above a threshold that usually precedes a DIMM failure.</span></li>
<li><a href="/slurm-lua/healthcheck-kernel-version/">Health check: node runs the expected kernel</a> <span>Drain nodes that are not running the expected kernel release, for example after a rolling update where a few nodes missed their reboot.</span></li>
</ul></section>
<section class="script-group"><h3 id="power-boot"><a href="/slurm-lua/power-boot/">Power saving, reboot and node features</a></h3><ul>
<li><a href="/slurm-lua/resumeprogram-ipmi-power-on/">ResumeProgram: power nodes on with IPMI</a> <span>Expand the hostlist Slurm passes in and power each node on through its BMC.</span></li>
<li><a href="/slurm-lua/suspendprogram-ipmi-power-off/">SuspendProgram: power idle nodes off with IPMI</a> <span>Power down the nodes Slurm hands over for suspension, skipping any that are on a keep-alive list or still have someone logged in.</span></li>
<li><a href="/slurm-lua/rebootprogram-safe-reboot/">RebootProgram: reboot a node cleanly</a> <span>Reboot a node on scontrol reboot after syncing disks and logging who asked.</span></li>
<li><a href="/slurm-lua/node-features-helper-smt/">node_features/helpers script: switch SMT on or off</a> <span>A helper for the node_features/helpers plugin that reports whether SMT is active and switches it when a job asks for the other setting with --constraint=smt_on or smt_off.</span></li>
<li><a href="/slurm-lua/unkillablestepprogram-collect-evidence/">UnkillableStepProgram: capture why a step would not die</a> <span>When slurmd gives up killing a step, save the process table and stack state of the stuck processes to a file before the node is drained.</span></li>
</ul></section>
<section class="script-group"><h3 id="notifications"><a href="/slurm-lua/notifications/">Mail, triggers and alerts</a></h3><ul>
<li><a href="/slurm-lua/mailprog-log-only/">MailProg: log notifications instead of mailing</a> <span>A MailProg replacement that appends each notification to a log file and sends nothing.</span></li>
<li><a href="/slurm-lua/mailprog-webhook/">MailProg: send job notifications to a chat webhook</a> <span>Post each job notification to a chat webhook instead of email, naming the recipient in the message.</span></li>
<li><a href="/slurm-lua/mailprog-rate-limit/">MailProg: rate-limit mail per recipient</a> <span>Forward notifications to the real mailer but cap how many each recipient gets per hour, counting in small state files.</span></li>
<li><a href="/slurm-lua/mailprog-with-seff/">MailProg: add a job efficiency summary to end-of-job mail</a> <span>Send end-of-job notifications with the output of seff in the body, so users see CPU and memory efficiency without having to look it up.</span></li>
<li><a href="/slurm-lua/mailprog-domain-filter/">MailProg: deliver only to approved mail domains</a> <span>Pass notifications to the real mailer only when the recipient is in an approved domain, and log the rest.</span></li>
<li><a href="/slurm-lua/strigger-node-down-notify/">strigger program: alert when nodes go down</a> <span>A trigger program that records nodes going down, with the reason Slurm holds for each, and sends one summary message.</span></li>
<li><a href="/slurm-lua/strigger-ctld-failover-notify/">strigger program: alert on controller failover</a> <span>A trigger program that sends an alert when the backup controller takes over, or the primary resumes.</span></li>
</ul></section>
<section class="script-group"><h3 id="admin-tools"><a href="/slurm-lua/admin-tools/">Admin utilities</a></h3><ul>
<li><a href="/slurm-lua/queue-summary-by-user/">Summarize the queue by user</a> <span>Print running and pending job counts and CPUs for each user, busiest first.</span></li>
<li><a href="/slurm-lua/pending-reasons-summary/">Count pending jobs by reason</a> <span>Tabulate the reasons jobs are pending, most common first.</span></li>
<li><a href="/slurm-lua/drained-nodes-report/">List drained and down nodes with reason and age</a> <span>Print every drained or down node with its reason, who set it and how many days ago, oldest first.</span></li>
<li><a href="/slurm-lua/long-pending-jobs/">Find jobs that have been pending for a long time</a> <span>List jobs that have waited longer than a threshold, with their reason.</span></li>
<li><a href="/slurm-lua/partition-utilization/">Show CPU utilization per partition</a> <span>Print allocated, idle and unavailable CPUs for each partition with a percentage and a small bar.</span></li>
<li><a href="/slurm-lua/idle-gpu-report/">Report GPU nodes that are idle</a> <span>List nodes that have GPUs and are currently idle, with their GPU type and count.</span></li>
<li><a href="/slurm-lua/user-time-limit-accuracy/">Report how well users estimate walltime</a> <span>For each user, compare elapsed time with requested time over recently completed jobs and print the average percentage used.</span></li>
<li><a href="/slurm-lua/completing-jobs-report/">Find jobs stuck in the completing state</a> <span>List jobs that have been in CG (completing) state longer than a few minutes, with their nodes.</span></li>
<li><a href="/slurm-lua/expand-hostlist/">Expand a Slurm hostlist expression in pure Lua</a> <span>Expand hostlist expressions such as node[001-003,007],gpu[1-2] into one name per line without calling scontrol.</span></li>
<li><a href="/slurm-lua/sbatch-script-lint/">Lint a batch script before submitting it</a> <span>Check a batch script for the mistakes that waste the most queue time: Windows line endings, a missing shebang, directives after the first command, no time limit and mistyped #SBATCH lines.</span></li>
<li><a href="/slurm-lua/slurm-conf-lint/">Check slurm.conf for common omissions</a> <span>Read slurm.conf and report settings that are commonly forgotten or left at risky defaults, such as missing health checks, no task plugin or unlimited job arrays.</span></li>
<li><a href="/slurm-lua/reservation-calendar/">Print upcoming reservations as a calendar</a> <span>List reservations starting in the next days in time order with their nodes and duration.</span></li>
</ul></section>
<section class="script-group"><h3 id="framework"><a href="/slurm-lua/framework/">Running several rules together</a></h3><ul>
<li><a href="/slurm-lua/job-submit-chain/">Run several job_submit.lua rule files in order</a> <span>Slurm loads exactly one job_submit.lua.</span></li>
<li><a href="/slurm-lua/job-submit-skeleton/">A commented job_submit.lua starting template</a> <span>A minimal job_submit.lua with both required functions, the usual helper for rejecting with a message, and comments on the things that trip people up: unset values, modify semantics and logging.</span></li>
</ul></section>
</div>

<script>
(function(){
  var q=document.getElementById('script-q'),all=document.getElementById('script-all'),count=document.getElementById('script-count');
  if(!q||!all)return;
  var items=[].slice.call(all.querySelectorAll('li')),groups=[].slice.call(all.querySelectorAll('.script-group'));
  function run(){
    var words=q.value.toLowerCase().split(/\s+/).filter(Boolean),shown=0;
    items.forEach(function(li){
      var t=li.textContent.toLowerCase(),ok=words.every(function(w){return t.indexOf(w)>-1});
      li.hidden=!ok;if(ok)shown++;
    });
    groups.forEach(function(g){g.hidden=!g.querySelector('li:not([hidden])')});
    count.textContent=words.length?shown+' of '+items.length+' scripts match':'';
    if(words.length&&shown){all.scrollIntoView({block:'nearest'})}
  }
  q.addEventListener('input',run);
  if(location.hash.indexOf('#q=')===0){q.value=decodeURIComponent(location.hash.slice(3));run()}
})();
</script>

