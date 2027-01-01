---
layout: resource
title: "PBS hook script library"
seo_title: "118 PBS hook scripts in Python: queuejob, execjob and more"
description: "118 single-purpose Python hook scripts for OpenPBS and PBS Professional: submission checks, routing, node prologue and epilogue, periodic health checks. Source and install steps for each."
permalink: /pbs-hooks/
parent_url: /scheduler-scripts/
parent_title: Scheduler script libraries
nav_section: guides
eyebrow: "118 scripts, one page each"
summary: "118 single-purpose Python hook scripts for OpenPBS and PBS Professional: submission checks, routing, node prologue and epilogue, periodic health checks. Source and install steps for each."
---
118 Python hook scripts for OpenPBS and PBS Professional, each doing one job: checking a submission, routing
it to a queue, preparing or cleaning a node, or watching node health. Every hook is a single file with its
settings at the top, the `qmgr` commands to install it, and a note on how it was checked.

The `pbs` module attributes used were checked against OpenPBS source commit cd7ab5edaf03. The hooks were exercised against a mock `pbs`
module, not on a live server, so import them on a test complex first.

[Download all hooks (.tar.gz)](/assets/pbs-hooks/wirewalk-pbs-hooks.tar.gz){: .download-link}
[Slurm versions of these rules](/slurm-lua/){: .download-link}

<div class="script-search"><label for="script-q">Find a script</label><input id="script-q" type="search" placeholder="for example: gpu, time limit, epilog, mail" autocomplete="off"><p class="small muted" id="script-count" aria-live="polite"></p></div>

## Browse by category

<div class="resource-grid script-cats">
<section class="resource-card"><h3><a href="/pbs-hooks/submission-validation/">Submission validation</a></h3><p>Queuejob and modifyjob hooks that reject malformed or oversized requests before they reach the scheduler.</p><p class="small muted">17 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/defaults-autofill/">Defaults and auto-fill</a></h3><p>Hooks that fill in missing walltime, memory, placement and environment values so users do not have to.</p><p class="small muted">11 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/queue-routing/">Queue routing</a></h3><p>Hooks that place jobs in the right queue from their resource request and control who can move jobs between queues.</p><p class="small muted">9 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/accounting-projects/">Accounts and projects</a></h3><p>Hooks that require, validate and lock the account or project a job is charged to, and check allocation balances.</p><p class="small muted">7 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/priority-fairness/">Priority and fairness guards</a></h3><p>Hooks that cap user priority, throttle submissions and stop one user from monopolizing a queue.</p><p class="small muted">7 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/gpu-policy/">GPU policy</a></h3><p>Hooks that validate GPU requests, keep CPU-only work off GPU nodes and check GPU health on the execution host.</p><p class="small muted">8 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/arrays-interactive/">Job arrays and interactive jobs</a></h3><p>Limits and defaults for job arrays and interactive sessions.</p><p class="small muted">6 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/hygiene/">Naming, paths and mail hygiene</a></h3><p>Hooks that keep job names, output paths, shells, environment variables and mail settings sane.</p><p class="small muted">7 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/reservations-maintenance/">Reservations and maintenance windows</a></h3><p>Reservation policy hooks and guards that keep jobs from running into planned maintenance.</p><p class="small muted">5 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/licenses/">Licenses</a></h3><p>Hooks and scheduler helper scripts for software license requests and license availability.</p><p class="small muted">2 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/node-setup-cleanup/">Node setup and cleanup</a></h3><p>Execution host hooks for per-job scratch space, process cleanup, cache drops and job output.</p><p class="small muted">10 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/health-load/">Node health and custom resources</a></h3><p>Execution host hooks that check node health, take bad nodes offline and publish custom resource values.</p><p class="small muted">9 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/audit-notify/">Accounting, audit and notifications</a></h3><p>Hooks that write audit records for submissions, changes and job ends, and notify admins about problems.</p><p class="small muted">9 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/energy-power/">Energy and power</a></h3><p>Hooks that measure job energy, publish node power draw and manage CPU frequency governors.</p><p class="small muted">4 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/containers/">Containers</a></h3><p>Hooks that validate container image requests and clean up after containerized jobs.</p><p class="small muted">3 scripts</p></section>
<section class="resource-card"><h3><a href="/pbs-hooks/admin-utilities/">Admin utilities</a></h3><p>Standalone Python command-line helpers for PBS administrators, not hooks.</p><p class="small muted">4 scripts</p></section>
</div>

## All 118 scripts

<div id="script-all" markdown="0">
<section class="script-group"><h3 id="submission-validation"><a href="/pbs-hooks/submission-validation/">Submission validation</a></h3><ul>
<li><a href="/pbs-hooks/require-walltime/">Require a walltime on every PBS job</a> <span>Jobs without a walltime get the queue or server default, which is usually far too long and defeats backfill.</span></li>
<li><a href="/pbs-hooks/cap-walltime-by-queue/">Cap PBS job walltime per queue</a> <span>The built-in resources_max.walltime check gives users a terse error and no hint about which queue would accept the job.</span></li>
<li><a href="/pbs-hooks/reject-short-walltime-jobs/">Reject very short PBS jobs outside the debug queue</a> <span>Thousands of one-minute jobs cost more in scheduling and node setup than they do in compute.</span></li>
<li><a href="/pbs-hooks/require-memory-request/">Require a memory request on every PBS job</a> <span>A job with no memory request is scheduled as if it needs none, so several can land on one node and push it into swap or the OOM killer.</span></li>
<li><a href="/pbs-hooks/cap-memory-per-cpu/">Cap memory per CPU in PBS job requests</a> <span>A chunk that asks for 1 core and most of a node's memory blocks the other cores on that node, and one that asks for more memory than any node has never runs.</span></li>
<li><a href="/pbs-hooks/cap-total-cores-per-job/">Cap the total cores a single PBS job can request</a> <span>One oversized request can sit at the top of the queue and hold back everything behind it while the scheduler drains nodes for it.</span></li>
<li><a href="/pbs-hooks/require-select-syntax/">Reject old nodes= and ncpus= PBS requests</a> <span>Old-style requests are converted by the server with rules most users do not know, and the result often differs from what they meant.</span></li>
<li><a href="/pbs-hooks/reject-oversized-chunks/">Reject PBS chunks larger than any node</a> <span>A chunk with more ncpus or GPUs than any single node offers stays queued forever with a comment most users never read.</span></li>
<li><a href="/pbs-hooks/block-exclusive-placement/">Block place=excl on shared PBS queues</a> <span>A two-core job with place=excl holds an entire node and the accounting only shows two cores.</span></li>
<li><a href="/pbs-hooks/require-whole-node-core-counts/">Require whole-node core counts in a PBS queue</a> <span>In a queue that hands out whole nodes, a chunk of 3 cores still occupies all of them but is charged for 3.</span></li>
<li><a href="/pbs-hooks/restrict-submit-hosts/">Allow PBS job submission only from login nodes</a> <span>Jobs that submit jobs from compute nodes can multiply without limit and bypass login-node controls.</span></li>
<li><a href="/pbs-hooks/block-system-users/">Block root and system accounts from running PBS jobs</a> <span>Jobs run as root or as a service account bypass quotas and leave files other users cannot clean up.</span></li>
<li><a href="/pbs-hooks/cap-exported-environment-size/">Cap the size of the environment passed to PBS jobs</a> <span>qsub -V copies the whole login environment, including shell functions and module state, into every job record.</span></li>
<li><a href="/pbs-hooks/restrict-qalter-walltime-increase/">Stop users extending PBS walltime with qalter</a> <span>If users can qalter walltime upward, every limit checked at submission can be undone a minute later.</span></li>
<li><a href="/pbs-hooks/validate-job-dependencies/">Validate PBS job dependencies at submission</a> <span>A dependency on a job ID that never existed, or that belongs to someone else, leaves the new job held with no obvious reason.</span></li>
<li><a href="/pbs-hooks/cap-deferred-start-time/">Limit how far ahead PBS jobs can be deferred</a> <span>Jobs parked months ahead with qsub -a count against queue limits, survive maintenance in odd states and are usually forgotten.</span></li>
<li><a href="/pbs-hooks/require-rerunnable-in-preempt-queue/">Require rerunnable jobs in a preemptible PBS queue</a> <span>A low-priority queue that is preempted by requeue only works if its jobs can be rerun.</span></li>
</ul></section>
<section class="script-group"><h3 id="defaults-autofill"><a href="/pbs-hooks/defaults-autofill/">Defaults and auto-fill</a></h3><ul>
<li><a href="/pbs-hooks/default-walltime-by-queue/">Set a default PBS walltime per queue</a> <span>Without a walltime the scheduler assumes the queue maximum, which blocks backfill around the job.</span></li>
<li><a href="/pbs-hooks/default-mem-per-cpu/">Fill in PBS memory from cores when none is requested</a> <span>Users who only think in cores submit chunks with no memory, and the scheduler then packs them as if they use none.</span></li>
<li><a href="/pbs-hooks/default-place-by-queue/">Set a default PBS place spec per queue</a> <span>The server-wide default placement suits either packed serial work or scattered MPI work, not both.</span></li>
<li><a href="/pbs-hooks/default-project-from-group/">Set the PBS project from the user's Unix group</a> <span>Jobs submitted without -P carry the placeholder project and fall out of usage reports.</span></li>
<li><a href="/pbs-hooks/set-omp-threads-at-launch/">Set OMP_NUM_THREADS from the PBS allocation</a> <span>OpenMP and BLAS libraries default to one thread per core on the whole node, so a 4-core job on a 128-core node starts 128 threads.</span></li>
<li><a href="/pbs-hooks/export-site-variables-at-launch/">Export site variables into every PBS job</a> <span>Site paths and cluster names change over time and user scripts hard-code them.</span></li>
<li><a href="/pbs-hooks/join-output-by-default/">Join PBS stdout and stderr by default</a> <span>By default every job writes separate .o and .e files, which doubles file counts on shared filesystems and splits error messages from their context.</span></li>
<li><a href="/pbs-hooks/enable-shrink-to-fit/">Turn long PBS jobs into shrink-to-fit jobs</a> <span>Checkpointing jobs can use whatever time is free before a reservation or maintenance window, but only if they are submitted as shrink-to-fit.</span></li>
<li><a href="/pbs-hooks/tolerate-node-failures-for-large-jobs/">Let large PBS jobs tolerate node failures at start</a> <span>The more nodes a job spans, the more likely one of them fails its prologue or join and sends the whole job back to the queue.</span></li>
<li><a href="/pbs-hooks/set-sandbox-private-by-queue/">Run PBS jobs in a private sandbox per queue</a> <span>Jobs that run in the home directory leave temporary files behind and collide with each other.</span></li>
<li><a href="/pbs-hooks/set-default-job-umask/">Set a site umask for PBS job output files</a> <span>MoM creates a job's stdout and stderr with umask 077 unless the job carries a umask attribute, so teammates cannot read each other's output.</span></li>
</ul></section>
<section class="script-group"><h3 id="queue-routing"><a href="/pbs-hooks/queue-routing/">Queue routing</a></h3><ul>
<li><a href="/pbs-hooks/route-gpu-jobs-to-gpu-queue/">Route PBS jobs that request GPUs to the GPU queue</a> <span>Users forget -q gpu, and a GPU request in a CPU queue either never runs or runs with the wrong limits.</span></li>
<li><a href="/pbs-hooks/route-by-walltime/">Route PBS jobs to short, medium or long queues</a> <span>Most users submit everything to the default queue, so short jobs wait behind long ones even when a short queue exists.</span></li>
<li><a href="/pbs-hooks/route-large-memory-jobs/">Route high-memory PBS jobs to the himem queue</a> <span>High-memory nodes are few, so they should run only the jobs that cannot fit elsewhere.</span></li>
<li><a href="/pbs-hooks/route-by-core-count/">Route PBS jobs by total core count</a> <span>Serial and small threaded jobs fragment the nodes that large MPI jobs need.</span></li>
<li><a href="/pbs-hooks/route-by-unix-group/">Route PBS jobs to a queue by Unix group</a> <span>Groups that bought nodes expect their jobs to land on them without remembering a queue name.</span></li>
<li><a href="/pbs-hooks/block-direct-submission-to-execution-queues/">Force PBS submissions through the routing queue</a> <span>When users submit straight to an execution queue they skip the routing rules that sort jobs by size and time.</span></li>
<li><a href="/pbs-hooks/restrict-qmove-destinations/">Control which PBS queues users can qmove jobs into</a> <span>qmove lets a user sidestep the checks made at submission by moving a queued job into a queue with looser limits.</span></li>
<li><a href="/pbs-hooks/recheck-limits-on-qmove/">Re-check walltime and size limits on PBS qmove</a> <span>Limits enforced in a queuejob hook are checked once, at submission.</span></li>
<li><a href="/pbs-hooks/route-interactive-jobs/">Route interactive PBS jobs to the interactive queue</a> <span>Interactive sessions need to start within seconds, which only works on a small pool kept free of batch work.</span></li>
</ul></section>
<section class="script-group"><h3 id="accounting-projects"><a href="/pbs-hooks/accounting-projects/">Accounts and projects</a></h3><ul>
<li><a href="/pbs-hooks/require-account-string/">Require an account string on every PBS job</a> <span>Usage that is not tagged with an account cannot be billed or reported.</span></li>
<li><a href="/pbs-hooks/validate-account-from-file/">Check PBS account strings against a membership file</a> <span>A format check does not stop users charging work to someone else's account.</span></li>
<li><a href="/pbs-hooks/require-project/">Require a project on every PBS job</a> <span>PBS assigns a placeholder project when the user gives none, so fairshare and reports lump that work together.</span></li>
<li><a href="/pbs-hooks/check-allocation-balance/">Reject PBS jobs that exceed the project's allocation</a> <span>Without a balance check, a project can queue far more work than it has hours for and only find out at the end of the quarter.</span></li>
<li><a href="/pbs-hooks/hold-job-when-allocation-exhausted/">Hold PBS jobs at run time when the allocation is spent</a> <span>A balance check at submission is stale by the time a job reaches the front of the queue.</span></li>
<li><a href="/pbs-hooks/update-allocation-ledger/">Deduct used core-hours from a ledger when PBS jobs end</a> <span>Balance checks are only as good as the balance they read.</span></li>
<li><a href="/pbs-hooks/lock-account-after-submission/">Lock the PBS account and project after submission</a> <span>Checks on the account at submission mean little if qalter -A can swap it afterwards.</span></li>
</ul></section>
<section class="script-group"><h3 id="priority-fairness"><a href="/pbs-hooks/priority-fairness/">Priority and fairness guards</a></h3><ul>
<li><a href="/pbs-hooks/cap-user-priority/">Cap the priority users can give their own PBS jobs</a> <span>If the job sort formula includes job priority, any user can jump the queue with qsub -p 1023.</span></li>
<li><a href="/pbs-hooks/limit-queued-core-hours-per-user/">Limit the core-hours one user can have queued in PBS</a> <span>Job-count limits treat a one-core test and a thousand-core week the same.</span></li>
<li><a href="/pbs-hooks/throttle-submission-rate/">Throttle PBS job submissions per user per minute</a> <span>A shell loop that calls qsub thousands of times can make the server unresponsive for everyone.</span></li>
<li><a href="/pbs-hooks/reject-duplicate-queued-jobs/">Reject accidental duplicate PBS submissions</a> <span>A script run twice or a retry loop without a check leaves pairs of identical jobs that waste allocation and overwrite each other's output.</span></li>
<li><a href="/pbs-hooks/block-suspended-users/">Block PBS submissions from suspended users</a> <span>When an account is suspended for policy or security reasons the user should get a clear message, not a silent ACL denial.</span></li>
<li><a href="/pbs-hooks/defer-large-jobs-to-off-hours/">Start large PBS jobs only outside business hours</a> <span>Draining nodes for one huge job during the day leaves the cluster idle just when interactive and short work is busiest.</span></li>
<li><a href="/pbs-hooks/set-preempt-targets-for-urgent-queue/">Limit which PBS jobs an urgent queue may preempt</a> <span>By default a high-priority job may preempt any lower-priority job, including long production runs.</span></li>
</ul></section>
<section class="script-group"><h3 id="gpu-policy"><a href="/pbs-hooks/gpu-policy/">GPU policy</a></h3><ul>
<li><a href="/pbs-hooks/require-gpu-request-in-gpu-queue/">Keep CPU-only jobs out of the PBS GPU queue</a> <span>GPU nodes have plenty of cores, so CPU-only jobs submitted to the GPU queue run fine and leave the GPUs idle but unreachable.</span></li>
<li><a href="/pbs-hooks/cap-gpus-per-job/">Cap GPUs per job and per chunk in PBS</a> <span>GPUs are the scarcest resource on most clusters, and a single job asking for all of them blocks everyone else for its whole walltime.</span></li>
<li><a href="/pbs-hooks/enforce-cpus-per-gpu/">Enforce a CPU-to-GPU ratio in PBS GPU requests</a> <span>A chunk that takes one GPU and most of a node's cores leaves the node's other GPUs with no cores to serve them.</span></li>
<li><a href="/pbs-hooks/check-gpus-before-job/">Check GPU health on the node before a PBS job starts</a> <span>A GPU that has fallen off the bus makes every job sent to that node fail in its first seconds, and the scheduler keeps sending more.</span></li>
<li><a href="/pbs-hooks/kill-leftover-gpu-processes/">Kill a PBS job's leftover GPU processes at job end</a> <span>Processes that detach from the job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory.</span></li>
<li><a href="/pbs-hooks/publish-gpu-health/">Publish GPU health as a PBS node resource</a> <span>GPU faults usually show up as rising ECC counts or temperatures before jobs start failing.</span></li>
<li><a href="/pbs-hooks/detect-gpu-count-at-startup/">Set a PBS node's GPU count when MoM starts</a> <span>Hand-maintained ngpus values drift from reality after hardware swaps, and a node that advertises a GPU it no longer has fails jobs.</span></li>
<li><a href="/pbs-hooks/set-gpu-exclusive-process-mode/">Set GPUs to exclusive-process mode for PBS jobs</a> <span>In the default compute mode several processes can open the same GPU, so a stray process silently shares it with the job.</span></li>
</ul></section>
<section class="script-group"><h3 id="arrays-interactive"><a href="/pbs-hooks/arrays-interactive/">Job arrays and interactive jobs</a></h3><ul>
<li><a href="/pbs-hooks/cap-array-size/">Cap the size of PBS job arrays</a> <span>The server-wide max_array_size applies to every queue alike and reports a bare error.</span></li>
<li><a href="/pbs-hooks/default-array-run-limit/">Give large PBS job arrays a default concurrency limit</a> <span>An array of thousands of subjobs with no concurrency limit starts on every free slot the moment it is eligible.</span></li>
<li><a href="/pbs-hooks/block-arrays-in-queues/">Block job arrays in selected PBS queues</a> <span>Debug and interactive queues promise a fast start for one small job per person.</span></li>
<li><a href="/pbs-hooks/cap-interactive-walltime/">Cap and default the walltime of interactive PBS jobs</a> <span>Interactive sessions are often left open and idle, holding cores or GPUs for days.</span></li>
<li><a href="/pbs-hooks/limit-interactive-sessions-per-user/">Limit concurrent interactive PBS sessions per user</a> <span>Queue run limits only work when interactive jobs live in one queue.</span></li>
<li><a href="/pbs-hooks/kill-idle-interactive-jobs/">End idle interactive PBS jobs</a> <span>Interactive sessions left at a shell prompt overnight hold resources that nobody is using.</span></li>
</ul></section>
<section class="script-group"><h3 id="hygiene"><a href="/pbs-hooks/hygiene/">Naming, paths and mail hygiene</a></h3><ul>
<li><a href="/pbs-hooks/sanitize-job-name/">Enforce a naming pattern for PBS jobs</a> <span>Job names end up in output file names, accounting records and monitoring dashboards.</span></li>
<li><a href="/pbs-hooks/restrict-output-paths/">Reject PBS jobs whose output cannot be delivered</a> <span>A job submitted from /tmp on a login node, or with -o pointing there, runs to completion and then loses its output because that path does not exist on the compute node.</span></li>
<li><a href="/pbs-hooks/restrict-mail-domains/">Restrict PBS job mail to approved domains</a> <span>qsub -M accepts any address, which turns a job array with mail enabled into a way to flood an external mailbox from your mail relay.</span></li>
<li><a href="/pbs-hooks/default-mail-address/">Set a deliverable mail address on PBS jobs</a> <span>When a job requests mail but gives no address, PBS sends to the job owner at the submission host, which usually bounces on a cluster.</span></li>
<li><a href="/pbs-hooks/strip-subjob-mail-for-arrays/">Stop per-subjob mail from large PBS job arrays</a> <span>With -m bej every subjob of an array sends its own begin and end mail.</span></li>
<li><a href="/pbs-hooks/restrict-job-shell/">Restrict the shells PBS jobs may request</a> <span>A -S path that exists on the user's laptop or on the login node but not on the compute nodes makes the job die at start with no output.</span></li>
<li><a href="/pbs-hooks/reject-dangerous-env-vars/">Reject PBS jobs that export LD_PRELOAD and similar</a> <span>qsub -V from a remote desktop or wrapper session copies variables like LD_PRELOAD that point at libraries missing on the compute nodes, and every command in the job then prints errors or crashes.</span></li>
</ul></section>
<section class="script-group"><h3 id="reservations-maintenance"><a href="/pbs-hooks/reservations-maintenance/">Reservations and maintenance windows</a></h3><ul>
<li><a href="/pbs-hooks/cap-reservation-size-and-duration/">Cap the size and length of PBS reservations</a> <span>An unrestricted pbs_rsub lets one user fence off the cluster for a week.</span></li>
<li><a href="/pbs-hooks/restrict-reservation-creators/">Restrict who can create PBS reservations</a> <span>Reservations take resources out of the scheduler's hands, so most sites want them created by staff or by a few trusted project leads.</span></li>
<li><a href="/pbs-hooks/lock-reservation-times/">Stop users extending PBS reservations</a> <span>Limits checked when a reservation is created can be undone with pbs_ralter.</span></li>
<li><a href="/pbs-hooks/hold-jobs-crossing-maintenance/">Keep PBS jobs from running into a maintenance window</a> <span>Jobs that are still running when maintenance starts have to be killed.</span></li>
<li><a href="/pbs-hooks/submission-freeze-switch/">Freeze PBS job submission with a flag file</a> <span>During a filesystem outage or an upgrade you want to stop new jobs arriving without stopping the server or editing every queue.</span></li>
</ul></section>
<section class="script-group"><h3 id="licenses"><a href="/pbs-hooks/licenses/">Licenses</a></h3><ul>
<li><a href="/pbs-hooks/require-license-request/">Add missing license requests to PBS jobs</a> <span>A job that starts without a license seat sits idle on its nodes or fails after queueing for hours.</span></li>
<li><a href="/pbs-hooks/license-count-for-server-dyn-res/">Report free FlexLM licenses to the PBS scheduler</a> <span>The PBS scheduler can query a script each cycle for the current value of a resource.</span></li>
</ul></section>
<section class="script-group"><h3 id="node-setup-cleanup"><a href="/pbs-hooks/node-setup-cleanup/">Node setup and cleanup</a></h3><ul>
<li><a href="/pbs-hooks/create-job-scratch-dir/">Create a per-job scratch directory on PBS nodes</a> <span>Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns.</span></li>
<li><a href="/pbs-hooks/remove-job-scratch-dir/">Remove the per-job scratch directory when a PBS job ends</a> <span>Local scratch fills up within days if job directories are not removed, and the next job then fails with no space.</span></li>
<li><a href="/pbs-hooks/clean-old-scratch-at-startup/">Remove stale scratch directories when PBS MoM starts</a> <span>When a node crashes or MoM is killed, the end-of-job cleanup never runs and scratch directories pile up.</span></li>
<li><a href="/pbs-hooks/kill-stray-user-processes/">Kill processes a PBS job left behind on the node</a> <span>Daemonized helpers and background tasks can outlive the job that started them and steal CPU and memory from the next job on the node.</span></li>
<li><a href="/pbs-hooks/clean-user-files-in-tmp/">Clean a user's /tmp and /dev/shm files after PBS jobs</a> <span>Files left in /dev/shm consume memory until the node reboots, and /tmp fills until jobs fail.</span></li>
<li><a href="/pbs-hooks/drop-page-cache-after-job/">Drop the page cache after whole-node PBS jobs</a> <span>After an I/O-heavy job most of a node's memory is page cache, spread unevenly over NUMA nodes.</span></li>
<li><a href="/pbs-hooks/check-filesystems-before-job/">Check required filesystems before a PBS job starts</a> <span>A node that lost its parallel filesystem mount accepts jobs and fails each one within seconds, draining the queue.</span></li>
<li><a href="/pbs-hooks/append-usage-summary-to-job-output/">Append a resource usage summary to PBS job output</a> <span>Most users never run qstat -xf on a finished job, so they keep asking for ten times the memory and cores they use.</span></li>
<li><a href="/pbs-hooks/rerun-job-on-node-failure/">Requeue PBS jobs that exit with infrastructure error codes</a> <span>When a job dies because the node lost a mount or a GPU, the user should not have to notice and resubmit.</span></li>
<li><a href="/pbs-hooks/snapshot-processes-before-kill/">Save a process snapshot before PBS kills a job</a> <span>When a job is killed at its walltime the user asks what it was doing, and by then the processes are gone.</span></li>
</ul></section>
<section class="script-group"><h3 id="health-load"><a href="/pbs-hooks/health-load/">Node health and custom resources</a></h3><ul>
<li><a href="/pbs-hooks/offline-node-on-failed-health-check/">Run a health script from PBS MoM and offline bad nodes</a> <span>Most sites already have a node health script; what is missing is the link to the scheduler.</span></li>
<li><a href="/pbs-hooks/publish-scratch-free-space/">Publish free local scratch space as a PBS resource</a> <span>Jobs that need local scratch fail when they land on a node whose disk is full of someone else's leftovers.</span></li>
<li><a href="/pbs-hooks/check-memory-errors/">Offline PBS nodes with uncorrectable memory errors</a> <span>A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results.</span></li>
<li><a href="/pbs-hooks/check-infiniband-link/">Offline PBS nodes whose InfiniBand link is down</a> <span>A node with a dead fabric port still runs serial jobs but hangs every MPI job that includes it.</span></li>
<li><a href="/pbs-hooks/check-clock-drift/">Offline PBS nodes whose clock has drifted</a> <span>Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything.</span></li>
<li><a href="/pbs-hooks/detect-load-without-jobs/">Flag PBS nodes that are busy but run no jobs</a> <span>A node with a load of 40 and no jobs is running something that escaped the batch system: leftover processes, a user logged in over ssh, or a runaway daemon.</span></li>
<li><a href="/pbs-hooks/publish-kernel-version/">Publish each PBS node's kernel version as a resource</a> <span>During a rolling kernel or driver update some nodes run the old image and some the new.</span></li>
<li><a href="/pbs-hooks/verify-node-memory-at-startup/">Offline PBS nodes that boot with missing memory</a> <span>A node that trains out a bad DIMM at boot comes up looking healthy with less memory than its peers, and jobs sized for the node type then fail or swap.</span></li>
<li><a href="/pbs-hooks/flag-oom-killed-jobs/">Record when the kernel OOM killer hit a PBS job</a> <span>A job killed for memory usually just shows exit status 137 and the user assumes the node crashed.</span></li>
</ul></section>
<section class="script-group"><h3 id="audit-notify"><a href="/pbs-hooks/audit-notify/">Accounting, audit and notifications</a></h3><ul>
<li><a href="/pbs-hooks/log-submissions-as-json/">Log every PBS job submission as a JSON line</a> <span>The accounting log records jobs once they are queued, in a format that needs a parser, and says nothing about rejected submissions that came before.</span></li>
<li><a href="/pbs-hooks/audit-qalter-changes/">Audit every qalter change to PBS jobs</a> <span>When a job's limits or account change after submission, the accounting log tells you that an alter happened but not clearly who asked for what.</span></li>
<li><a href="/pbs-hooks/audit-qmgr-changes/">Audit qmgr configuration changes on the PBS server</a> <span>A queue limit changes and nobody remembers who did it or what it was before.</span></li>
<li><a href="/pbs-hooks/log-node-state-changes/">Log PBS node state transitions</a> <span>pbsnodes shows what state a node is in now, not when it went down or how often it flaps.</span></li>
<li><a href="/pbs-hooks/write-job-end-record/">Write a JSON record when each PBS job ends</a> <span>The accounting E record holds everything about a finished job but in a key=value format with its own quoting rules.</span></li>
<li><a href="/pbs-hooks/mail-admin-on-abnormal-job-exit/">Mail admins when PBS jobs end with system-level errors</a> <span>Negative exit statuses mean PBS itself could not start or finish the job: a failed prologue, a stage-in error, a MoM that went away.</span></li>
<li><a href="/pbs-hooks/log-queue-wait-at-run/">Log how long each PBS job waited before it ran</a> <span>Wait time is the number users care about most and the one the scheduler does not report directly.</span></li>
<li><a href="/pbs-hooks/report-stuck-queued-jobs/">Report PBS jobs that have been queued for too long</a> <span>Jobs that can never run, because of an impossible request or a limit nobody will lift, sit in the queue for months.</span></li>
<li><a href="/pbs-hooks/report-long-down-nodes/">Send a daily digest of PBS nodes that stay down</a> <span>Nodes go offline for a quick fix and are forgotten, and capacity quietly shrinks.</span></li>
</ul></section>
<section class="script-group"><h3 id="energy-power"><a href="/pbs-hooks/energy-power/">Energy and power</a></h3><ul>
<li><a href="/pbs-hooks/set-cpu-governor-for-jobs/">Switch the CPU governor when PBS jobs start and end</a> <span>Idle nodes waste power under the performance governor, and busy nodes lose speed under a power-saving one.</span></li>
<li><a href="/pbs-hooks/record-job-energy/">Record the CPU energy used by each PBS job</a> <span>Energy per job is the basis for any efficiency report or energy-aware charging, and on Intel and AMD nodes the CPU packages already count it.</span></li>
<li><a href="/pbs-hooks/publish-node-power-draw/">Publish each PBS node's power draw as a resource</a> <span>To manage a power budget you first need to see power next to the scheduler's view of each node.</span></li>
<li><a href="/pbs-hooks/guard-cluster-power-cap/">Delay large PBS jobs while the cluster is near its power cap</a> <span>Sites with a contracted power limit or limited cooling need the scheduler to stop adding load when draw is high.</span></li>
</ul></section>
<section class="script-group"><h3 id="containers"><a href="/pbs-hooks/containers/">Containers</a></h3><ul>
<li><a href="/pbs-hooks/validate-container-image/">Restrict PBS container jobs to approved registries</a> <span>Container jobs that pull arbitrary images from the internet, or pass options such as --privileged, bypass the controls on the rest of the software stack.</span></li>
<li><a href="/pbs-hooks/check-container-image-on-node/">Check the container image exists before a PBS job starts</a> <span>A container job whose image path has a typo, or sits on a filesystem the compute nodes do not mount, waits in the queue and then fails in its first second with an obscure runtime error.</span></li>
<li><a href="/pbs-hooks/remove-leftover-containers/">Remove containers a PBS job left running</a> <span>Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after PBS has cleaned up the job's own processes.</span></li>
</ul></section>
<section class="script-group"><h3 id="admin-utilities"><a href="/pbs-hooks/admin-utilities/">Admin utilities</a></h3><ul>
<li><a href="/pbs-hooks/summarize-offline-nodes/">Summarize offline and down PBS nodes with reasons</a> <span>pbsnodes -l lists unavailable nodes one per line with no sense of which share a cause.</span></li>
<li><a href="/pbs-hooks/pending-reasons-summary/">Summarize why PBS jobs are waiting</a> <span>With thousands of queued jobs, reading comments one job at a time does not show the pattern.</span></li>
<li><a href="/pbs-hooks/core-hours-by-account/">Report PBS core-hours by account from accounting logs</a> <span>The accounting directory has one file per day of semicolon and key=value records.</span></li>
<li><a href="/pbs-hooks/walltime-accuracy-by-user/">Report how well PBS users estimate walltime</a> <span>Backfill works only as well as walltime requests are accurate, and a few users who always ask for the maximum can spoil it for everyone.</span></li>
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

