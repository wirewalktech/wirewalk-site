---
layout: resource
title: "LSF esub and elim script library"
seo_title: "88 LSF esub, elim and job control scripts"
description: "88 single-purpose scripts for IBM Spectrum LSF: esub submission checks, elim load indices, pre- and post-execution and job starters. Source and install steps for each."
permalink: /lsf-scripts/
parent_url: /scheduler-scripts/
parent_title: Scheduler script libraries
nav_section: guides
eyebrow: "88 scripts, one page each"
summary: "88 single-purpose scripts for IBM Spectrum LSF: esub submission checks, elim load indices, pre- and post-execution and job starters. Source and install steps for each."
---
88 scripts for IBM Spectrum LSF, each doing one job: an `esub` that checks or rewrites a submission, an
`elim` that reports a load index, a pre- or post-execution script, a job starter. Every script is a single
file with its settings at the top and the configuration lines needed to install it.

Variable names and output formats were checked against IBM Spectrum LSF 10.1.0 documentation. The scripts were run against sample
submission parameter files, not on a live LSF cluster, so try them on a test queue first.

[Download all scripts (.tar.gz)](/assets/lsf-scripts/wirewalk-lsf-scripts.tar.gz){: .download-link}
[Slurm versions of these rules](/slurm-lua/){: .download-link}

<div class="script-search"><label for="script-q">Find a script</label><input id="script-q" type="search" placeholder="for example: gpu, time limit, epilog, mail" autocomplete="off"><p class="small muted" id="script-count" aria-live="polite"></p></div>

## Browse by category

<div class="resource-grid script-cats">
<section class="resource-card"><h3><a href="/lsf-scripts/submission-validation/">Submission validation</a></h3><p>esub scripts that reject jobs with missing or oversized run limits, memory, slots or malformed options.</p><p class="small muted">15 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/defaults-autofill/">Defaults and auto-fill</a></h3><p>esub scripts that fill in missing bsub options such as run limit, memory, output files and application profile.</p><p class="small muted">8 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/queue-routing/">Queue routing</a></h3><p>esub scripts that choose or correct the queue from the job request.</p><p class="small muted">5 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/accounting-projects/">Projects and accounting</a></h3><p>esub scripts that require and validate the project, user group or job group a job is charged to.</p><p class="small muted">4 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/priority-fairness/">Priority and fairness guards</a></h3><p>esub and epsub scripts that cap user priority, throttle submissions and limit pending jobs.</p><p class="small muted">4 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/gpu-policy/">GPU policy</a></h3><p>esub scripts and execution-side checks for GPU requests and GPU health.</p><p class="small muted">5 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/arrays-interactive/">Job arrays and interactive jobs</a></h3><p>Limits for job arrays and interactive sessions.</p><p class="small muted">4 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/hygiene/">Naming, paths and mail hygiene</a></h3><p>esub scripts that keep job names, output paths, working directories and mail settings sane.</p><p class="small muted">5 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/reservations-maintenance/">Reservations and maintenance windows</a></h3><p>Advance reservation checks and guards that keep jobs out of planned maintenance.</p><p class="small muted">2 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/licenses/">Licenses</a></h3><p>esub checks and elim scripts for software license requests and license counts.</p><p class="small muted">2 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/node-setup-cleanup/">Pre-exec and post-exec</a></h3><p>Queue-level and host-level pre-execution and post-execution scripts for scratch space and cleanup.</p><p class="small muted">5 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/load-indices/">External load indices (elim)</a></h3><p>elim scripts that report site-defined dynamic resources to LIM for scheduling and host selection.</p><p class="small muted">9 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/health-checks/">Host health checks</a></h3><p>Pre-exec checks and elims that keep jobs off unhealthy hosts.</p><p class="small muted">3 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/audit-notify/">Audit logging and notifications</a></h3><p>epsub, eexec and post-exec scripts that record submissions and job ends and notify users or admins.</p><p class="small muted">6 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/energy-power/">Energy and power</a></h3><p>Scripts that measure job energy, report host power draw and set CPU frequency policy.</p><p class="small muted">3 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/containers/">Containers</a></h3><p>esub checks and job starters for container images and container runtimes.</p><p class="small muted">3 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/job-starters/">Job starters</a></h3><p>Queue-level job starter wrappers that set up the environment around the user command.</p><p class="small muted">3 scripts</p></section>
<section class="resource-card"><h3><a href="/lsf-scripts/admin-utilities/">Admin utilities</a></h3><p>Standalone helpers for LSF administrators.</p><p class="small muted">2 scripts</p></section>
</div>

## All 88 scripts

<div id="script-all" markdown="0">
<section class="script-group"><h3 id="submission-validation"><a href="/lsf-scripts/submission-validation/">Submission validation</a></h3><ul>
<li><a href="/lsf-scripts/require-run-limit/">Require a run limit on every LSF job</a> <span>Jobs without a run limit are assumed to run forever, so LSF cannot backfill around them or tell users when work will start.</span></li>
<li><a href="/lsf-scripts/cap-run-limit-by-queue/">Cap the LSF run limit per queue with a clear message</a> <span>When a run limit exceeds the queue's RUNLIMIT, bsub answers with a one-line error that does not say what the limit is.</span></li>
<li><a href="/lsf-scripts/require-memory-request/">Require a memory request on every LSF job</a> <span>A job that reserves no memory can be dispatched to a host that is already full, and the host then swaps or the OOM killer picks a victim.</span></li>
<li><a href="/lsf-scripts/cap-memory-limit/">Reject LSF memory limits larger than any host</a> <span>A job that asks for more memory than any host has never starts, and its pending reason is easy to miss.</span></li>
<li><a href="/lsf-scripts/cap-slots-per-job/">Cap the slots a single LSF job can request</a> <span>A very large parallel request sits at the head of the queue while LSF reserves slots for it, delaying everything behind.</span></li>
<li><a href="/lsf-scripts/require-single-host-span/">Keep LSF jobs in the SMP queue on one host</a> <span>A threaded program submitted with -n 16 and no span can be given slots on several hosts, where it runs 16 threads on the first host's 4 slots.</span></li>
<li><a href="/lsf-scripts/restrict-submit-hosts/">Allow LSF job submission only from login hosts</a> <span>Jobs that call bsub from inside a job can multiply without anyone noticing until the queue is full.</span></li>
<li><a href="/lsf-scripts/block-root-submissions/">Block root and system accounts from submitting LSF jobs</a> <span>Jobs submitted as root or a service account run with that identity on the execution hosts and leave files ordinary cleanup cannot touch.</span></li>
<li><a href="/lsf-scripts/restrict-host-selection/">Stop LSF users pinning jobs to specific hosts</a> <span>Users who learn which hosts are fastest start pinning every job to them with -m, which unbalances the cluster and breaks when those hosts are down.</span></li>
<li><a href="/lsf-scripts/block-exclusive-jobs/">Block bsub -x exclusive jobs outside chosen LSF queues</a> <span>A one-slot job submitted with -x occupies a whole host while accounting shows one slot.</span></li>
<li><a href="/lsf-scripts/block-bmod-run-limit-increase/">Stop LSF users changing run limits with bmod</a> <span>Limits checked at submission can be undone a minute later with bmod -W.</span></li>
<li><a href="/lsf-scripts/cap-deferred-start-time/">Limit how far ahead LSF jobs can be scheduled to start</a> <span>Jobs parked months ahead with -b count against pending limits, outlive the environment they were written for and are usually forgotten.</span></li>
<li><a href="/lsf-scripts/require-rerunnable-in-preemptable-queue/">Require rerunnable jobs in a preemptable LSF queue</a> <span>A low-priority queue that gives way by requeueing jobs only works if its jobs can restart from the beginning.</span></li>
<li><a href="/lsf-scripts/block-user-pre-exec/">Block job-level pre-exec and post-exec commands in LSF</a> <span>A user pre-exec command that exits non-zero sends the job back to the queue to be tried on the next host, and the next, so one bad script churns through the cluster.</span></li>
<li><a href="/lsf-scripts/block-reserved-resources-in-resreq/">Stop LSF users requesting admin-only resources</a> <span>Boolean resources used to tag special hosts, and shared resources used for internal bookkeeping, are visible to every user in lsinfo.</span></li>
</ul></section>
<section class="script-group"><h3 id="defaults-autofill"><a href="/lsf-scripts/defaults-autofill/">Defaults and auto-fill</a></h3><ul>
<li><a href="/lsf-scripts/default-run-limit-by-queue/">Set a default LSF run limit per queue</a> <span>A job with no run limit is treated as endless, so nothing can be backfilled around it.</span></li>
<li><a href="/lsf-scripts/default-memory-reservation/">Add a default memory reservation to LSF jobs</a> <span>Users who only think in cores submit jobs that reserve no memory, and LSF then packs them onto hosts as if they used none.</span></li>
<li><a href="/lsf-scripts/default-output-file/">Give LSF jobs an output file instead of mailing output</a> <span>A batch job submitted without -o has its whole output mailed to the user when it ends.</span></li>
<li><a href="/lsf-scripts/default-project-from-group/">Set the LSF project from the user's Unix group</a> <span>Jobs submitted without -P are recorded under the project named default and drop out of per-project reports.</span></li>
<li><a href="/lsf-scripts/default-core-limit-zero/">Disable core dumps for LSF jobs by default</a> <span>A crashing MPI job can write one multi-gigabyte core file per rank into a shared directory.</span></li>
<li><a href="/lsf-scripts/set-app-profile-from-command/">Pick the LSF application profile from the command name</a> <span>Application profiles carry the right run limits, pre-exec steps and resource requirements for a code, but only if users remember -app.</span></li>
<li><a href="/lsf-scripts/set-thread-count-from-slots/">Set OMP_NUM_THREADS from the LSF slot count</a> <span>OpenMP programs start one thread per core of the host unless told otherwise, so a 4-slot job on a 64-core host runs 64 threads.</span></li>
<li><a href="/lsf-scripts/default-job-group/">Put every LSF job in a per-user job group</a> <span>Job groups let you cap running jobs per group and act on many jobs at once, but only jobs submitted with -g belong to one.</span></li>
</ul></section>
<section class="script-group"><h3 id="queue-routing"><a href="/lsf-scripts/queue-routing/">Queue routing</a></h3><ul>
<li><a href="/lsf-scripts/route-gpu-jobs-to-gpu-queue/">Route LSF jobs that request GPUs to the GPU queue</a> <span>Users forget -q gpu, and a GPU request in a CPU queue pends forever on hosts that have no GPUs.</span></li>
<li><a href="/lsf-scripts/route-by-run-limit/">Route LSF jobs to short, normal or long queues by run limit</a> <span>Most users submit everything to the default queue, so five-minute jobs wait behind two-day ones even where a short queue exists.</span></li>
<li><a href="/lsf-scripts/route-large-memory-jobs/">Route high-memory LSF jobs to the himem queue</a> <span>Large-memory hosts are few, so they should run the jobs that fit nowhere else.</span></li>
<li><a href="/lsf-scripts/route-interactive-jobs/">Route interactive LSF jobs to the interactive queue</a> <span>Interactive sessions need to start at once, which only works on a pool kept free for them.</span></li>
<li><a href="/lsf-scripts/route-by-slot-count/">Route LSF jobs by slot count</a> <span>Serial jobs scattered over every host fragment the cluster so that large parallel jobs cannot find whole hosts.</span></li>
</ul></section>
<section class="script-group"><h3 id="accounting-projects"><a href="/lsf-scripts/accounting-projects/">Projects and accounting</a></h3><ul>
<li><a href="/lsf-scripts/require-project/">Require a project on every LSF job</a> <span>Usage recorded under the default project cannot be charged or reported.</span></li>
<li><a href="/lsf-scripts/validate-project-membership/">Check LSF projects against a membership file</a> <span>A format check does not stop a user charging work to another group's project.</span></li>
<li><a href="/lsf-scripts/check-allocation-balance/">Reject LSF jobs that exceed the project's allocation</a> <span>Without a balance check a project can queue far more work than it has hours for and discover it only in the quarterly report.</span></li>
<li><a href="/lsf-scripts/lock-project-on-bmod/">Lock the LSF project and user group after submission</a> <span>Checking the project at submission means little if bmod -P can swap it afterwards.</span></li>
</ul></section>
<section class="script-group"><h3 id="priority-fairness"><a href="/lsf-scripts/priority-fairness/">Priority and fairness guards</a></h3><ul>
<li><a href="/lsf-scripts/cap-user-priority/">Cap the priority users can give their own LSF jobs</a> <span>With user-assigned job priority enabled, everyone soon submits at the maximum and the feature stops meaning anything.</span></li>
<li><a href="/lsf-scripts/throttle-submission-rate/">Throttle LSF job submissions per user per minute</a> <span>A shell loop that calls bsub ten thousand times slows mbatchd for everyone.</span></li>
<li><a href="/lsf-scripts/block-suspended-users/">Block LSF submissions from suspended users</a> <span>When an account is suspended from the batch system the user should see why, not a bare permission error.</span></li>
<li><a href="/lsf-scripts/defer-large-jobs-to-off-hours/">Start large LSF jobs only outside business hours</a> <span>Reserving slots for one very large job during the day idles hosts just when short and interactive work is busiest.</span></li>
</ul></section>
<section class="script-group"><h3 id="gpu-policy"><a href="/lsf-scripts/gpu-policy/">GPU policy</a></h3><ul>
<li><a href="/lsf-scripts/require-gpu-request-in-gpu-queue/">Keep CPU-only jobs out of the LSF GPU queue</a> <span>GPU hosts have many cores, so CPU-only jobs in the GPU queue run happily and leave the GPUs idle but unreachable.</span></li>
<li><a href="/lsf-scripts/cap-gpus-per-job/">Cap the GPUs one LSF job can request</a> <span>GPUs are the scarcest resource on most clusters, and one job holding all of them blocks every other user for its whole run limit.</span></li>
<li><a href="/lsf-scripts/force-gpu-exclusive-mode/">Make LSF GPU jobs exclusive by default</a> <span>In shared mode LSF may place several jobs on one GPU, and the second job then fails with out-of-memory or halves the first one's speed.</span></li>
<li><a href="/lsf-scripts/require-gpu-option-syntax/">Require bsub -gpu instead of raw ngpus rusage strings</a> <span>GPU requests hidden in a -R rusage string bypass the -gpu handling that sets exclusivity, MPS and GPU affinity, and other policy scripts cannot read them reliably.</span></li>
<li><a href="/lsf-scripts/kill-leftover-gpu-processes/">Kill an LSF job's leftover GPU processes</a> <span>Processes that detach from a job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory.</span></li>
</ul></section>
<section class="script-group"><h3 id="arrays-interactive"><a href="/lsf-scripts/arrays-interactive/">Job arrays and interactive jobs</a></h3><ul>
<li><a href="/lsf-scripts/cap-array-size/">Cap the size of LSF job arrays per queue</a> <span>The array size limit in lsb.params is one number for the whole cluster.</span></li>
<li><a href="/lsf-scripts/default-array-slot-limit/">Give LSF job arrays a default concurrency limit</a> <span>An array of thousands of elements with no slot limit starts on every free slot the moment it becomes eligible.</span></li>
<li><a href="/lsf-scripts/block-arrays-in-queues/">Block job arrays in selected LSF queues</a> <span>Debug and interactive queues promise a fast start for one small job per person.</span></li>
<li><a href="/lsf-scripts/cap-interactive-run-limit/">Cap and default the run limit of interactive LSF jobs</a> <span>Interactive sessions get left open and idle, holding slots or GPUs for days.</span></li>
</ul></section>
<section class="script-group"><h3 id="hygiene"><a href="/lsf-scripts/hygiene/">Naming, paths and mail hygiene</a></h3><ul>
<li><a href="/lsf-scripts/sanitize-job-name/">Enforce a naming pattern for LSF jobs</a> <span>Job names end up in output file names, in dependency expressions and in monitoring dashboards.</span></li>
<li><a href="/lsf-scripts/restrict-output-paths/">Reject LSF jobs whose output cannot be delivered</a> <span>A job submitted from /tmp on a login host, or with -o pointing there, runs to the end and then loses its output because that path is different on the execution host.</span></li>
<li><a href="/lsf-scripts/restrict-mail-recipients/">Restrict LSF job mail to approved domains</a> <span>bsub -u accepts any address, which turns a large job array with notifications into a way to flood an outside mailbox through your relay.</span></li>
<li><a href="/lsf-scripts/block-mail-on-large-arrays/">Refuse per-job mail on large LSF job arrays</a> <span>With -B or -N every element of a job array sends its own mail.</span></li>
<li><a href="/lsf-scripts/clear-preload-variables/">Stop LD_PRELOAD leaking from login sessions into LSF jobs</a> <span>bsub copies the whole login environment into the job.</span></li>
</ul></section>
<section class="script-group"><h3 id="reservations-maintenance"><a href="/lsf-scripts/reservations-maintenance/">Reservations and maintenance windows</a></h3><ul>
<li><a href="/lsf-scripts/submission-freeze-switch/">Freeze LSF job submission with a flag file</a> <span>During a filesystem outage or an upgrade you want to stop new jobs arriving without shutting down mbatchd or closing every queue.</span></li>
<li><a href="/lsf-scripts/hold-jobs-crossing-maintenance/">Keep LSF jobs from running into a maintenance window</a> <span>Jobs still running when maintenance begins have to be killed.</span></li>
</ul></section>
<section class="script-group"><h3 id="licenses"><a href="/lsf-scripts/licenses/">Licenses</a></h3><ul>
<li><a href="/lsf-scripts/require-license-rusage/">Add missing license reservations to LSF jobs</a> <span>A job that starts without a license seat either fails at once or sits on its hosts waiting.</span></li>
<li><a href="/lsf-scripts/flexlm-license-elim/">Report free FlexLM license seats to LSF with an elim</a> <span>Jobs that reserve a license resource only wait correctly if LSF knows how many seats are free.</span></li>
</ul></section>
<section class="script-group"><h3 id="node-setup-cleanup"><a href="/lsf-scripts/node-setup-cleanup/">Pre-exec and post-exec</a></h3><ul>
<li><a href="/lsf-scripts/create-job-scratch-dir/">Create a per-job scratch directory in an LSF pre-exec</a> <span>Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns.</span></li>
<li><a href="/lsf-scripts/remove-job-scratch-dir/">Remove the per-job scratch directory in an LSF post-exec</a> <span>Local scratch fills within days if job directories are not removed, and the next job then fails for lack of space.</span></li>
<li><a href="/lsf-scripts/kill-stray-job-processes/">Kill processes an LSF job left behind on its hosts</a> <span>Daemonized helpers and detached MPI ranks can outlive the job that started them and take CPU and memory from the next job on the host.</span></li>
<li><a href="/lsf-scripts/clean-user-files-in-tmp/">Clean a user's /tmp and /dev/shm files after LSF jobs</a> <span>Files left in /dev/shm use memory until the host reboots, and /tmp fills until jobs fail.</span></li>
<li><a href="/lsf-scripts/drop-page-cache-post-exec/">Drop the page cache after exclusive LSF jobs</a> <span>After an I/O-heavy job most of a host's memory is page cache, spread unevenly across NUMA nodes, and the next job gets remote memory and runs slower.</span></li>
</ul></section>
<section class="script-group"><h3 id="load-indices"><a href="/lsf-scripts/load-indices/">External load indices (elim)</a></h3><ul>
<li><a href="/lsf-scripts/scratch-free-space-elim/">Report free local scratch space to LSF with an elim</a> <span>The built-in tmp index covers /tmp only.</span></li>
<li><a href="/lsf-scripts/gpu-health-elim/">Report GPU temperature and ECC errors to LSF with an elim</a> <span>GPU faults usually show as rising temperatures or ECC counts before jobs begin to fail.</span></li>
<li><a href="/lsf-scripts/filesystem-mounted-elim/">Report missing filesystem mounts to LSF with an elim</a> <span>A host that loses a shared filesystem keeps accepting jobs and fails them all.</span></li>
<li><a href="/lsf-scripts/infiniband-link-elim/">Report InfiniBand link state to LSF with an elim</a> <span>A host with a dead fabric port runs serial jobs normally but hangs every MPI job that includes it.</span></li>
<li><a href="/lsf-scripts/memory-errors-elim/">Report memory error counts to LSF with an elim</a> <span>A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results.</span></li>
<li><a href="/lsf-scripts/filesystem-latency-elim/">Report shared filesystem latency to LSF with an elim</a> <span>A mount can be present and still unusably slow from one host, because of a bad link or a stuck client.</span></li>
<li><a href="/lsf-scripts/clock-offset-elim/">Report each host's clock offset to LSF with an elim</a> <span>Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything.</span></li>
<li><a href="/lsf-scripts/oom-kill-count-elim/">Report recent OOM kills per host to LSF with an elim</a> <span>When the kernel OOM killer fires, jobs die with a bare exit code and users assume the host crashed.</span></li>
<li><a href="/lsf-scripts/cpu-temperature-elim/">Report CPU temperature to LSF with an elim</a> <span>A failed fan or a blocked air path shows as one host running far hotter than its neighbours before it throttles or shuts down.</span></li>
</ul></section>
<section class="script-group"><h3 id="health-checks"><a href="/lsf-scripts/health-checks/">Host health checks</a></h3><ul>
<li><a href="/lsf-scripts/check-filesystems-pre-exec/">Check required filesystems in an LSF pre-exec</a> <span>A host that lost its shared filesystem accepts jobs and fails each one in seconds, draining the queue.</span></li>
<li><a href="/lsf-scripts/check-gpus-pre-exec/">Check GPU health in an LSF pre-exec</a> <span>A GPU that has fallen off the bus makes every job sent to that host fail in its first seconds, and LSF keeps sending more.</span></li>
<li><a href="/lsf-scripts/close-hosts-on-failed-health/">Close LSF hosts that fail a health check and reopen them</a> <span>Most sites have a host health script; the missing piece is the link to LSF.</span></li>
</ul></section>
<section class="script-group"><h3 id="audit-notify"><a href="/lsf-scripts/audit-notify/">Audit logging and notifications</a></h3><ul>
<li><a href="/lsf-scripts/log-submissions-as-json/">Log every LSF submission, accepted or failed, to syslog</a> <span>lsb.events records jobs that were accepted, in a format that needs a parser, and nothing about submissions that failed.</span></li>
<li><a href="/lsf-scripts/print-submission-summary/">Tell LSF users where their job actually went</a> <span>When esubs route jobs and fill in defaults, what is queued is not what the user typed.</span></li>
<li><a href="/lsf-scripts/audit-job-start-eexec/">Log LSF job starts on the execution host with eexec</a> <span>Security teams ask which user ran what on a host at a given time, and want the answer from the host's own logs rather than from the scheduler.</span></li>
<li><a href="/lsf-scripts/save-job-script-copy/">Keep a copy of every LSF job script</a> <span>When a user asks why a job from last month behaved differently, the script they submitted has usually been edited since.</span></li>
<li><a href="/lsf-scripts/write-job-end-record/">Write a JSON record when each LSF job ends</a> <span>lsb.acct holds everything about finished jobs in a positional format that needs a dedicated parser.</span></li>
<li><a href="/lsf-scripts/mail-admin-on-job-failure/">Mail LSF admins when jobs end with chosen exit codes</a> <span>Some exit codes point at the platform rather than the user's program: a wrapper that could not reach the license server, a filesystem error, a bus error.</span></li>
</ul></section>
<section class="script-group"><h3 id="energy-power"><a href="/lsf-scripts/energy-power/">Energy and power</a></h3><ul>
<li><a href="/lsf-scripts/record-job-energy/">Record CPU energy per LSF job with RAPL counters</a> <span>Energy per job is the basis for efficiency reports and energy-aware charging, and on Intel and AMD hosts the CPU packages already count it.</span></li>
<li><a href="/lsf-scripts/set-cpu-governor-pre-post/">Switch the CPU governor around exclusive LSF jobs</a> <span>Idle hosts waste power under the performance governor, and busy hosts lose speed under a power-saving one.</span></li>
<li><a href="/lsf-scripts/node-power-elim/">Report host power draw to LSF with an elim</a> <span>To manage a power budget you first need to see power next to the scheduler's view of each host.</span></li>
</ul></section>
<section class="script-group"><h3 id="containers"><a href="/lsf-scripts/containers/">Containers</a></h3><ul>
<li><a href="/lsf-scripts/validate-container-image/">Restrict LSF container jobs to approved image locations</a> <span>Container jobs that pull arbitrary images from the internet or pass options such as --privileged bypass the controls on the rest of your software stack.</span></li>
<li><a href="/lsf-scripts/remove-leftover-containers/">Remove containers an LSF job left running</a> <span>Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after LSF has cleaned up the job's own processes.</span></li>
<li><a href="/lsf-scripts/apptainer-job-starter/">LSF job starter that runs jobs inside an Apptainer image</a> <span>Users want to run their command in a container without wrapping every job script in the runtime's syntax.</span></li>
</ul></section>
<section class="script-group"><h3 id="job-starters"><a href="/lsf-scripts/job-starters/">Job starters</a></h3><ul>
<li><a href="/lsf-scripts/module-environment-starter/">LSF job starter that gives jobs a clean module environment</a> <span>LSF copies the submission environment into the job, including whatever modules the user had loaded at the time.</span></li>
<li><a href="/lsf-scripts/limit-core-and-umask-starter/">LSF job starter that sets umask and resource limits</a> <span>Jobs inherit limits and umask from the daemon that starts them, not from the user's login shell, so output files come out with surprising permissions and codes fail on a low stack or file limit.</span></li>
<li><a href="/lsf-scripts/low-priority-nice-starter/">LSF job starter that runs scavenger jobs at low priority</a> <span>Jobs in an opportunistic queue should not slow down the paying work they share a host with.</span></li>
</ul></section>
<section class="script-group"><h3 id="admin-utilities"><a href="/lsf-scripts/admin-utilities/">Admin utilities</a></h3><ul>
<li><a href="/lsf-scripts/run-esub-locally/">Test an LSF esub from the command line without bsub</a> <span>Debugging an esub by submitting real jobs is slow and fills the queue with test jobs.</span></li>
<li><a href="/lsf-scripts/check-elim-output/">Validate the output of an LSF elim before installing it</a> <span>An elim with a malformed report line is ignored without much explanation, and the resource simply never appears in lsload.</span></li>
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

