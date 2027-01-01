SMI = '''
def _smi(fields):
    """Query nvidia-smi; return a list of rows (lists of strings) or None."""
    rc, out = _run([NVIDIA_SMI, "--query-gpu=" + fields,
                    "--format=csv,noheader,nounits"])
    if rc != 0:
        return None
    return [[c.strip() for c in line.split(",")] for line in out.splitlines()
            if line.strip()]
'''

SCRIPTS = [
dict(
    slug="require-gpu-request-in-gpu-queue",
    title="Keep CPU-only jobs out of the PBS GPU queue",
    description="PBS queuejob hook that rejects jobs submitted to GPU queues without an ngpus request, so GPU nodes are not filled with CPU-only work.",
    event="queuejob", category="gpu-policy",
    summary="GPU nodes have plenty of cores, so CPU-only jobs submitted to the GPU queue run fine and leave the GPUs idle but unreachable. This hook requires a GPU request in GPU queues.",
    how=["Applies to queues listed in GPU_QUEUES.",
         "Adds up ngpus over the select chunks or the job-wide request.",
         "Rejects jobs that request none, with the syntax to use."],
    config=[("GPU_QUEUES", ["gpu", "gpu-debug"], "Queues that serve GPU nodes."),
            ("EXEMPT_USERS", ["root"], "Users allowed to run CPU-only jobs there (for maintenance).")],
    custom=["ngpus"],
    body=RL + QN + SEL + TOT + '''
def main(e):
    job = e.job
    queue = _qname(job)
    if queue not in GPU_QUEUES or e.requestor in EXEMPT_USERS:
        e.accept()
    if _total(job, "ngpus") <= 0:
        e.reject("Queue '%s' is for GPU jobs. Request GPUs, for example "
                 "-l select=1:ncpus=8:ngpus=1, or use a CPU queue." % queue)
    e.accept()
''',
    tests=[dict(name="gpu job", job={"queue": "gpu", "Resource_List": {"select": "1:ncpus=8:ngpus=1"}}, expect="accept"),
           dict(name="cpu job in gpu queue", job={"queue": "gpu", "Resource_List": {"select": "1:ncpus=8"}}, expect="reject", match="ngpus=1"),
           dict(name="cpu queue", job={"queue": "workq", "Resource_List": {"select": "1:ncpus=8"}}, expect="accept")],
    keywords=["pbs gpu queue cpu only jobs", "pbs require ngpus", "pbs gpu nodes idle gpus", "pbs gpu policy hook"],
    related=["route-gpu-jobs-to-gpu-queue", "cap-gpus-per-job", "enforce-cpus-per-gpu"],
),
dict(
    slug="cap-gpus-per-job",
    title="Cap GPUs per job and per chunk in PBS",
    description="PBS queuejob hook that limits the total number of GPUs one job may request, with a separate lower limit for debug and interactive queues.",
    event="queuejob", category="gpu-policy",
    summary="GPUs are the scarcest resource on most clusters, and a single job asking for all of them blocks everyone else for its whole walltime. This hook sets a per-job ceiling by queue.",
    how=["Adds up ngpus over all select chunks.",
         "Looks up the limit for the submission queue, falling back to the default.",
         "Rejects jobs above the limit with both numbers in the message."],
    config=[("MAX_GPUS", {"gpu-debug": 1, "interactive-gpu": 1, "gpu": 16}, "Most GPUs per job, per queue."),
            ("DEFAULT_MAX_GPUS", 8, "Limit for queues not listed."),
            ("EXEMPT_USERS", ["root"], "Users not subject to the limit.")],
    custom=["ngpus"],
    body=RL + QN + SEL + TOT + '''
def main(e):
    job = e.job
    gpus = _total(job, "ngpus")
    if gpus <= 0 or e.requestor in EXEMPT_USERS:
        e.accept()
    queue = _qname(job)
    limit = MAX_GPUS.get(queue, DEFAULT_MAX_GPUS)
    if gpus > limit:
        e.reject("job requests %d GPUs; queue '%s' allows %d per job."
                 % (gpus, queue or "default", limit))
    e.accept()
''',
    tests=[dict(name="within", job={"queue": "gpu", "Resource_List": {"select": "2:ncpus=8:ngpus=4"}}, expect="accept"),
           dict(name="over", job={"queue": "gpu", "Resource_List": {"select": "8:ncpus=8:ngpus=4"}}, expect="reject", match="32 GPUs"),
           dict(name="debug limit", job={"queue": "gpu-debug", "Resource_List": {"select": "1:ncpus=8:ngpus=2"}}, expect="reject", match="allows 1"),
           dict(name="no gpus", job={"Resource_List": {"select": "8:ncpus=8"}}, expect="accept")],
    caveats=["This is a per-job cap. Use max_run_res.ngpus on the queue or server to limit a user's GPUs across running jobs."],
    keywords=["pbs max gpus per job", "pbs ngpus limit", "pbs gpu hogging", "pbs gpu queue limits"],
    related=["require-gpu-request-in-gpu-queue", "enforce-cpus-per-gpu", "route-gpu-jobs-to-gpu-queue"],
),
dict(
    slug="enforce-cpus-per-gpu",
    title="Enforce a CPU-to-GPU ratio in PBS GPU requests",
    description="PBS queuejob hook that rejects GPU chunks asking for more cores per GPU than the node ratio allows, so GPUs are not stranded without cores.",
    event="queuejob", category="gpu-policy",
    summary="A chunk that takes one GPU and most of a node's cores leaves the node's other GPUs with no cores to serve them. This hook keeps core requests in proportion to GPU requests.",
    how=["Looks at each select chunk that requests ngpus.",
         "Computes ncpus divided by ngpus for the chunk.",
         "Rejects chunks above MAX_CPUS_PER_GPU, and optionally chunks below MIN_CPUS_PER_GPU."],
    config=[("MAX_CPUS_PER_GPU", 16, "Most cores per GPU in a chunk (node cores divided by node GPUs)."),
            ("MIN_CPUS_PER_GPU", 1, "Fewest cores per GPU in a chunk.")],
    custom=["ngpus"],
    body=RL + SEL + '''
def main(e):
    for _, res in _chunks(e.job):
        gpus = int(res.get("ngpus", 0))
        if gpus <= 0:
            continue
        ncpus = int(res.get("ncpus", 1))
        ratio = ncpus / float(gpus)
        if ratio > MAX_CPUS_PER_GPU:
            e.reject("chunk asks for %d cores with %d GPU(s); at most %d cores "
                     "per GPU are allowed." % (ncpus, gpus, MAX_CPUS_PER_GPU))
        if ratio < MIN_CPUS_PER_GPU:
            e.reject("chunk asks for %d cores with %d GPU(s); request at least "
                     "%d core(s) per GPU." % (ncpus, gpus, MIN_CPUS_PER_GPU))
    e.accept()
''',
    tests=[dict(name="ok", job={"Resource_List": {"select": "1:ncpus=16:ngpus=2"}}, expect="accept"),
           dict(name="too many cores", job={"Resource_List": {"select": "1:ncpus=64:ngpus=1"}}, expect="reject", match="at most 16"),
           dict(name="too few cores", job={"Resource_List": {"select": "1:ncpus=2:ngpus=4"}}, expect="reject", match="at least 1"),
           dict(name="cpu chunk ignored", job={"Resource_List": {"select": "1:ncpus=64"}}, expect="accept")],
    keywords=["pbs cpus per gpu", "pbs gpu cpu ratio", "pbs stranded gpus", "pbs ngpus ncpus policy"],
    related=["cap-gpus-per-job", "require-gpu-request-in-gpu-queue", "cap-memory-per-cpu"],
),
dict(
    slug="check-gpus-before-job",
    title="Check GPU health on the node before a PBS job starts",
    description="PBS execjob_begin hook that runs nvidia-smi before a GPU job starts; if the GPUs do not answer or some are missing it offlines the node and requeues.",
    event="execjob_begin", category="gpu-policy", alarm=60,
    summary="A GPU that has fallen off the bus makes every job sent to that node fail in its first seconds, and the scheduler keeps sending more. This hook tests the GPUs first, takes the node out and puts the job back in the queue.",
    how=["Skips jobs that request no GPUs.",
         "Runs nvidia-smi and counts the GPUs that answer.",
         "If the command fails or fewer GPUs answer than the vnode advertises, marks the node offline with a comment, flags the job for rerun and rejects the start."],
    config=[("NVIDIA_SMI", "/usr/bin/nvidia-smi", "Path to nvidia-smi."),
            ("COMMENT_PREFIX", "gpu-check: ", "Prefix of the vnode comment set when the node is offlined.")],
    custom=["ngpus"], imports="import subprocess",
    body=RL + RUN + SMI + OFFLINE + '''
def main(e):
    job = e.job
    if not _rl(job, "ngpus"):
        e.accept()
    me = pbs.get_local_nodename()
    expected = 0
    if me in e.vnode_list:
        try:
            expected = int(e.vnode_list[me].resources_available["ngpus"] or 0)
        except Exception:
            expected = 0
    rows = _smi("index")
    if rows is None:
        reason = "nvidia-smi failed"
    elif len(rows) < max(expected, 1):
        reason = "%d of %d GPUs answer" % (len(rows), expected)
    else:
        e.accept()
    _offline(e, reason)
    job.rerun()
    e.reject("%s on %s; job requeued" % (reason, me))
''',
    tests=[dict(name="healthy", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo 0; echo 1"}, job={"Resource_List": {"ngpus": 2}}, vnodes=[{"name": "node001", "resources_available": {"ngpus": 2}}], expect="accept"),
           dict(name="gpu missing", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo 0"}, job={"Resource_List": {"ngpus": 2}}, vnodes=[{"name": "node001", "resources_available": {"ngpus": 2}}], expect="reject", match="1 of 2",
                check=["vnl['node001'].state == pbs.ND_OFFLINE", "job._rerun", "'gpu-check' in vnl['node001'].comment"]),
           dict(name="smi fails", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "exit 9"}, job={"Resource_List": {"ngpus": 1}}, expect="reject", match="nvidia-smi failed", check=["job._rerun"]),
           dict(name="cpu job skipped", cfg={"NVIDIA_SMI": "{tmp}/bin/none"}, job={"Resource_List": {"ncpus": 2}}, expect="accept")],
    caveats=["On a multi-vnode host the GPU count may live on child vnodes rather than the natural vnode; the check then only verifies that at least one GPU answers.",
             "nvidia-smi can take several seconds on a busy node; the install sets a 60 second hook alarm."],
    keywords=["pbs gpu health check", "pbs nvidia-smi prologue", "pbs offline node bad gpu", "pbs requeue job gpu failure"],
    related=["publish-gpu-health", "kill-leftover-gpu-processes", "detect-gpu-count-at-startup"],
),
dict(
    slug="kill-leftover-gpu-processes",
    title="Kill a PBS job's leftover GPU processes at job end",
    description="PBS execjob_end hook that finds processes still holding GPU memory whose environment carries the ended job's ID and kills them, freeing the GPU.",
    event="execjob_end", category="gpu-policy", alarm=60,
    summary="Processes that detach from the job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory. This hook removes only the processes that belong to the job that just ended.",
    how=["Lists the PIDs of compute processes on the GPUs with nvidia-smi.",
         "Reads each PID's environment from /proc and keeps those whose PBS_JOBID equals the ending job.",
         "Sends SIGKILL to those PIDs and logs what was killed."],
    config=[("NVIDIA_SMI", "/usr/bin/nvidia-smi", "Path to nvidia-smi."),
            ("PROC", "/proc", "Location of procfs."),
            ("DRY_RUN", False, "Log the processes that would be killed without killing them.")],
    imports="import os;import signal;import subprocess",
    body=RUN + '''
def _job_of(pid):
    try:
        with open(os.path.join(PROC, str(pid), "environ"), "rb") as fh:
            for item in fh.read().split(b"\\0"):
                if item.startswith(b"PBS_JOBID="):
                    return item.split(b"=", 1)[1].decode("ascii", "replace")
    except (IOError, OSError):
        pass
    return None


def main(e):
    jid = str(e.job.id)
    rc, out = _run([NVIDIA_SMI, "--query-compute-apps=pid",
                    "--format=csv,noheader"])
    if rc != 0:
        e.accept()  # no GPUs here, or the driver is not loaded
    for tok in out.split():
        if not tok.isdigit() or _job_of(tok) != jid:
            continue
        pbs.logjobmsg(jid, "%s: %s leftover GPU process %s"
                      % (e.hook_name, "would kill" if DRY_RUN else "killing", tok))
        if not DRY_RUN:
            try:
                os.kill(int(tok), signal.SIGKILL)
            except OSError:
                pass
    e.accept()
''',
    tests=[dict(name="no gpu node", cfg={"NVIDIA_SMI": "{tmp}/bin/none"}, job={}, expect="accept", check=["joblog == ''"]),
           dict(name="leftover found (dry run)", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "PROC": "{tmp}/proc", "DRY_RUN": True}, stubs={"nvidia-smi": "echo 4001; echo 4002"},
                files={"{tmp}/proc/4001/environ": "HOME=/home/alice\0PBS_JOBID=123.pbs-server\0", "{tmp}/proc/4002/environ": "PBS_JOBID=999.pbs-server\0"}, job={}, expect="accept",
                check=["'would kill leftover GPU process 4001' in joblog", "'4002' not in joblog"]),
           dict(name="other job only", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi", "PROC": "{tmp}/proc"}, stubs={"nvidia-smi": "echo 4002"}, files={"{tmp}/proc/4002/environ": "PBS_JOBID=999.pbs-server\0"}, job={}, expect="accept", check=["joblog == ''"])],
    caveats=["A process that clears its environment is not recognised; the cgroups hook remains the reliable way to contain job processes.",
             "execjob_end runs on every node of the job, so each node cleans its own GPUs."],
    keywords=["pbs gpu memory not freed", "pbs zombie gpu process", "pbs epilogue kill gpu processes", "cuda out of memory after previous job"],
    related=["check-gpus-before-job", "kill-stray-user-processes", "publish-gpu-health"],
),
dict(
    slug="publish-gpu-health",
    title="Publish GPU health as a PBS node resource",
    description="PBS exechost_periodic hook that checks GPU temperature and uncorrected ECC errors with nvidia-smi and publishes a gpu_health value on the vnode.",
    event="exechost_periodic", category="gpu-policy", freq=300, alarm=60,
    summary="GPU faults usually show up as rising ECC counts or temperatures before jobs start failing. This hook turns those readings into a node resource that admins can list and jobs can select on, and offlines nodes with hard errors.",
    how=["Queries each GPU's temperature and uncorrected volatile ECC count.",
         "Sets resources_available.gpu_health to ok, hot or ecc, and gpu_temp to the hottest GPU.",
         "Offlines the node on ECC errors when OFFLINE_ON_ECC is True."],
    config=[("NVIDIA_SMI", "/usr/bin/nvidia-smi", "Path to nvidia-smi."),
            ("MAX_TEMP_C", 90, "Temperature above which a GPU is reported hot."),
            ("OFFLINE_ON_ECC", True, "Take the node offline when uncorrected ECC errors are present."),
            ("COMMENT_PREFIX", "gpu-health: ", "Prefix of the vnode comment set when the node is offlined.")],
    custom=["gpu_health", "gpu_temp"], imports="import subprocess",
    body=RUN + SMI + OFFLINE + '''
def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    rows = _smi("temperature.gpu,ecc.errors.uncorrected.volatile.total")
    if rows is None:
        e.accept()  # not a GPU node
    temps, ecc = [], 0
    for row in rows:
        if row[0].isdigit():
            temps.append(int(row[0]))
        if len(row) > 1 and row[1].isdigit():
            ecc += int(row[1])
    vn = e.vnode_list[me]
    hottest = max(temps) if temps else 0
    health = "ecc" if ecc else ("hot" if hottest > MAX_TEMP_C else "ok")
    vn.resources_available["gpu_health"] = health
    vn.resources_available["gpu_temp"] = hottest
    if ecc and OFFLINE_ON_ECC:
        _offline(e, "%d uncorrected ECC errors" % ecc)
    e.accept()
''',
    tests=[dict(name="healthy", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo '55, 0'; echo '61, 0'"}, expect="accept",
                check=["vnl['node001'].resources_available['gpu_health'] == 'ok'", "vnl['node001'].resources_available['gpu_temp'] == 61", "vnl['node001'].state is None"]),
           dict(name="ecc", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo '55, 0'; echo '61, 3'"}, expect="accept",
                check=["vnl['node001'].resources_available['gpu_health'] == 'ecc'", "vnl['node001'].state == pbs.ND_OFFLINE"]),
           dict(name="hot", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo '95, [N/A]'"}, expect="accept", check=["vnl['node001'].resources_available['gpu_health'] == 'hot'"]),
           dict(name="not a gpu node", cfg={"NVIDIA_SMI": "{tmp}/bin/none"}, expect="accept", check=["sets == []"])],
    caveats=["GPUs without ECC report [N/A]; those are treated as zero errors.",
             "Jobs only avoid unhealthy nodes if they select on it (for example -l select=1:ngpus=1:gpu_health=ok) or the node is offlined."],
    keywords=["pbs gpu ecc errors", "pbs gpu temperature resource", "pbs exechost_periodic custom resource", "pbs gpu node health"],
    related=["check-gpus-before-job", "detect-gpu-count-at-startup", "offline-node-on-failed-health-check"],
),
dict(
    slug="detect-gpu-count-at-startup",
    title="Set a PBS node's GPU count when MoM starts",
    description="PBS exechost_startup hook that counts GPUs with nvidia-smi when MoM starts and sets resources_available.ngpus and gpu_model on the local vnode.",
    event="exechost_startup", category="gpu-policy", alarm=60,
    summary="Hand-maintained ngpus values drift from reality after hardware swaps, and a node that advertises a GPU it no longer has fails jobs. This hook sets the count from what the driver reports at MoM start.",
    how=["Runs nvidia-smi and reads the name of each GPU.",
         "Sets resources_available.ngpus to the number found, including zero when KEEP_ZERO is True.",
         "Sets gpu_model to the model of the first GPU, with spaces replaced by underscores."],
    config=[("NVIDIA_SMI", "/usr/bin/nvidia-smi", "Path to nvidia-smi."),
            ("KEEP_ZERO", False, "Also set ngpus=0 on nodes where nvidia-smi is missing or fails.")],
    custom=["ngpus", "gpu_model"], imports="import subprocess",
    body=RUN + SMI + '''
def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    vn = e.vnode_list[me]
    rows = _smi("name")
    if rows is None:
        if KEEP_ZERO:
            vn.resources_available["ngpus"] = 0
        e.accept()
    vn.resources_available["ngpus"] = len(rows)
    if rows:
        vn.resources_available["gpu_model"] = rows[0][0].replace(" ", "_")
    pbs.logmsg(pbs.LOG_DEBUG, "%s: %s has %d GPUs" % (e.hook_name, me, len(rows)))
    e.accept()
''',
    tests=[dict(name="two gpus", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo 'Tesla V100'; echo 'Tesla V100'"}, expect="accept",
                check=["vnl['node001'].resources_available['ngpus'] == 2", "vnl['node001'].resources_available['gpu_model'] == 'Tesla_V100'"]),
           dict(name="cpu node", cfg={"NVIDIA_SMI": "{tmp}/bin/none"}, expect="accept", check=["sets == []"]),
           dict(name="cpu node zero", cfg={"NVIDIA_SMI": "{tmp}/bin/none", "KEEP_ZERO": True}, expect="accept", check=["vnl['node001'].resources_available['ngpus'] == 0"])],
    caveats=["If the cgroups hook manages GPUs on your nodes it already discovers devices; do not run both.",
             "Values set by a hook override qmgr settings until changed again."],
    keywords=["pbs ngpus automatic", "pbs exechost_startup hook", "pbs gpu count wrong", "pbs set resources_available from hook"],
    related=["publish-gpu-health", "check-gpus-before-job", "publish-kernel-version"],
),
dict(
    slug="set-gpu-exclusive-process-mode",
    title="Set GPUs to exclusive-process mode for PBS jobs",
    description="PBS execjob_begin and execjob_end hook that switches node GPUs to EXCLUSIVE_PROCESS compute mode while a job runs and back to DEFAULT when it ends.",
    event="execjob_begin,execjob_end", category="gpu-policy", alarm=60,
    summary="In the default compute mode several processes can open the same GPU, so a stray process silently shares it with the job. Exclusive-process mode makes the second process fail instead, which exposes leaks immediately.",
    how=["Acts only on jobs that request GPUs and only in queues listed in QUEUES.",
         "At job begin, runs nvidia-smi -c EXCLUSIVE_PROCESS.",
         "At job end, runs nvidia-smi -c DEFAULT."],
    config=[("NVIDIA_SMI", "/usr/bin/nvidia-smi", "Path to nvidia-smi."),
            ("QUEUES", ["gpu"], "Queues whose GPU nodes run one job at a time.")],
    custom=["ngpus"], imports="import subprocess",
    body=RL + RUN + '''
def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in QUEUES or not _rl(job, "ngpus"):
        e.accept()
    mode = "EXCLUSIVE_PROCESS" if e.type == pbs.EXECJOB_BEGIN else "DEFAULT"
    rc, out = _run([NVIDIA_SMI, "-c", mode])
    if rc != 0:
        pbs.logjobmsg(str(job.id), "%s: nvidia-smi -c %s failed: %s"
                      % (e.hook_name, mode, out.strip()[:200]))
    e.accept()
''',
    tests=[dict(name="begin", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo \"$@\" >> {tmp}/calls"}, job={"queue": "gpu", "Resource_List": {"ngpus": 1}}, expect="accept", check=["read(tmp + '/calls').strip() == '-c EXCLUSIVE_PROCESS'"]),
           dict(name="end", event="execjob_end", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "echo \"$@\" >> {tmp}/calls"}, job={"queue": "gpu", "Resource_List": {"ngpus": 1}}, expect="accept", check=["read(tmp + '/calls').strip() == '-c DEFAULT'"]),
           dict(name="failure logged", cfg={"NVIDIA_SMI": "{tmp}/bin/nvidia-smi"}, stubs={"nvidia-smi": "exit 3"}, job={"queue": "gpu", "Resource_List": {"ngpus": 1}}, expect="accept", check=["'failed' in joblog"]),
           dict(name="cpu job", cfg={"NVIDIA_SMI": "{tmp}/bin/none"}, job={"queue": "gpu"}, expect="accept", check=["joblog == ''"])],
    caveats=["The mode is set for every GPU on the node, so use it only where a node runs one GPU job at a time.",
             "MPS and some multi-process frameworks need the GPU shared between processes; exclude those queues."],
    keywords=["pbs gpu exclusive process", "nvidia-smi compute mode pbs", "pbs gpu shared by two jobs", "pbs gpu isolation"],
    related=["check-gpus-before-job", "kill-leftover-gpu-processes", "cap-gpus-per-job"],
),
# ------------------------------------------------------- arrays, interactive
dict(
    slug="cap-array-size",
    title="Cap the size of PBS job arrays",
    description="PBS queuejob hook that parses the qsub -J range and rejects job arrays with more subjobs than a per-queue limit, with the count in the message.",
    event="queuejob", category="arrays-interactive",
    summary="The server-wide max_array_size applies to every queue alike and reports a bare error. This hook gives per-queue limits and tells the user how many subjobs they asked for.",
    how=["Reads array_indices_submitted and parses start, end and step.",
         "Computes the number of subjobs.",
         "Rejects arrays above the limit for the submission queue."],
    config=[("MAX_SUBJOBS", {"debug": 10, "gpu": 500}, "Largest array per queue."),
            ("DEFAULT_MAX_SUBJOBS", 5000, "Limit for queues not listed.")],
    imports="import re",
    body=QN + '''
def main(e):
    job = e.job
    spec = job.array_indices_submitted
    if not spec:
        e.accept()
    m = re.match(r"^(\\d+)-(\\d+)(?::(\\d+))?", str(spec))
    if not m:
        e.accept()  # single index or a form PBS itself will validate
    start, end, step = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
    count = (end - start) // max(step, 1) + 1
    queue = _qname(job)
    limit = MAX_SUBJOBS.get(queue, DEFAULT_MAX_SUBJOBS)
    if count > limit:
        e.reject("array has %d subjobs; queue '%s' allows %d. Split the array "
                 "or pack several tasks into each subjob."
                 % (count, queue or "default", limit))
    e.accept()
''',
    tests=[dict(name="not an array", job={}, expect="accept"),
           dict(name="small", job={"array_indices_submitted": "1-100"}, expect="accept"),
           dict(name="too big", job={"array_indices_submitted": "1-20000"}, expect="reject", match="20000 subjobs"),
           dict(name="step counted", job={"queue": "debug", "array_indices_submitted": "0-100:10"}, expect="reject", match="11 subjobs")],
    keywords=["pbs max_array_size per queue", "pbs job array limit", "pbs qsub -J too large", "pbs array subjobs limit hook"],
    related=["default-array-run-limit", "block-arrays-in-queues", "throttle-submission-rate"],
),
dict(
    slug="default-array-run-limit",
    title="Give large PBS job arrays a default concurrency limit",
    description="PBS queuejob hook that sets max_run_subjobs on job arrays submitted without a %limit, so one array cannot occupy every free core at once.",
    event="queuejob", category="arrays-interactive",
    summary="An array of thousands of subjobs with no concurrency limit starts on every free slot the moment it is eligible. This hook applies a default cap that users can still lower or, within a ceiling, raise.",
    how=["Ignores jobs that are not arrays.",
         "If the array has no max_run_subjobs, sets it to DEFAULT_RUN_LIMIT.",
         "If the user asked for more than MAX_RUN_LIMIT, lowers it to that ceiling."],
    config=[("DEFAULT_RUN_LIMIT", 100, "Concurrent subjobs when the user gives no %limit."),
            ("MAX_RUN_LIMIT", 500, "Highest %limit a user may ask for.")],
    body='''
def main(e):
    job = e.job
    if not job.array_indices_submitted:
        e.accept()
    current = job.max_run_subjobs
    if current is None or str(current) == "":
        job.max_run_subjobs = DEFAULT_RUN_LIMIT
    elif int(current) > MAX_RUN_LIMIT:
        job.max_run_subjobs = MAX_RUN_LIMIT
    e.accept()
''',
    tests=[dict(name="not array", job={}, expect="accept", check=["job.max_run_subjobs is None"]),
           dict(name="default applied", job={"array_indices_submitted": "1-5000"}, expect="accept", check=["int(job.max_run_subjobs) == 100"]),
           dict(name="user value kept", job={"array_indices_submitted": "1-5000", "max_run_subjobs": 20}, expect="accept", check=["int(job.max_run_subjobs) == 20"]),
           dict(name="ceiling", job={"array_indices_submitted": "1-5000", "max_run_subjobs": 4000}, expect="accept", check=["int(job.max_run_subjobs) == 500"])],
    caveats=["max_run_subjobs (qsub -J 1-100%5) exists in current OpenPBS and recent PBS Professional; older versions do not have it and the hook will fail there."],
    keywords=["pbs array concurrency limit", "pbs max_run_subjobs", "pbs qsub -J percent limit", "pbs array takes all nodes"],
    related=["cap-array-size", "block-arrays-in-queues", "limit-queued-core-hours-per-user"],
),
dict(
    slug="block-arrays-in-queues",
    title="Block job arrays in selected PBS queues",
    description="PBS queuejob hook that rejects job arrays in queues meant for single sessions, such as interactive, debug or visualization queues.",
    event="queuejob", category="arrays-interactive",
    summary="Debug and interactive queues promise a fast start for one small job per person. A job array there takes every slot and removes that promise for everyone else.",
    how=["Checks whether the job is an array.",
         "Rejects arrays submitted to a queue in NO_ARRAY_QUEUES.",
         "Accepts everything else."],
    config=[("NO_ARRAY_QUEUES", ["debug", "interactive", "viz"], "Queues that do not accept job arrays.")],
    body=QN + '''
def main(e):
    job = e.job
    queue = _qname(job)
    if job.array_indices_submitted and queue in NO_ARRAY_QUEUES:
        e.reject("Job arrays are not accepted in queue '%s'." % queue)
    e.accept()
''',
    tests=[dict(name="array in workq", job={"queue": "workq", "array_indices_submitted": "1-10"}, expect="accept"),
           dict(name="array in debug", job={"queue": "debug", "array_indices_submitted": "1-10"}, expect="reject", match="debug"),
           dict(name="single in debug", job={"queue": "debug"}, expect="accept")],
    caveats=["Setting max_array_size=1 on the queue also blocks arrays; the hook only adds a clearer message."],
    keywords=["pbs no arrays in debug queue", "pbs block job arrays", "pbs max_array_size queue", "pbs array policy"],
    related=["cap-array-size", "default-array-run-limit", "route-interactive-jobs"],
),
dict(
    slug="cap-interactive-walltime",
    title="Cap and default the walltime of interactive PBS jobs",
    description="PBS queuejob hook that gives qsub -I sessions a default walltime and rejects interactive requests longer than a limit, with a lower one for GPUs.",
    event="queuejob", category="arrays-interactive",
    summary="Interactive sessions are often left open and idle, holding cores or GPUs for days. This hook bounds how long an interactive session can ask for and fills in a short default.",
    how=["Ignores batch jobs.",
         "Sets DEFAULT_WALLTIME on interactive jobs that give none.",
         "Rejects interactive jobs above MAX_WALLTIME, or above MAX_GPU_WALLTIME when GPUs are requested."],
    config=[("DEFAULT_WALLTIME", "01:00:00", "Walltime for interactive jobs that request none."),
            ("MAX_WALLTIME", "08:00:00", "Longest interactive session."),
            ("MAX_GPU_WALLTIME", "04:00:00", "Longest interactive session that holds GPUs.")],
    custom=["ngpus"],
    body=RL + SEL + TOT + '''
def main(e):
    job = e.job
    if not job.interactive:
        e.accept()
    wt = _rl(job, "walltime")
    if wt is None:
        job.Resource_List["walltime"] = pbs.duration(DEFAULT_WALLTIME)
        e.accept()
    gpu = _total(job, "ngpus") > 0
    limit = pbs.duration(MAX_GPU_WALLTIME if gpu else MAX_WALLTIME)
    if int(wt) > int(limit):
        e.reject("Interactive %ssessions are limited to %s; submit longer work "
                 "as a batch job." % ("GPU " if gpu else "", limit))
    e.accept()
''',
    tests=[dict(name="batch untouched", job={"Resource_List": {"walltime": "100:00:00"}}, expect="accept"),
           dict(name="default", job={"interactive": 1}, expect="accept", check=["int(job.Resource_List['walltime']) == 3600"]),
           dict(name="too long", job={"interactive": 1, "Resource_List": {"walltime": "24:00:00"}}, expect="reject", match="08:00:00"),
           dict(name="gpu limit", job={"interactive": 1, "Resource_List": {"walltime": "06:00:00", "select": "1:ncpus=4:ngpus=1"}}, expect="reject", match="GPU")],
    keywords=["pbs interactive job walltime limit", "pbs qsub -I time limit", "pbs idle interactive sessions", "pbs interactive gpu limit"],
    related=["route-interactive-jobs", "limit-interactive-sessions-per-user", "kill-idle-interactive-jobs"],
),
dict(
    slug="limit-interactive-sessions-per-user",
    title="Limit concurrent interactive PBS sessions per user",
    description="PBS queuejob hook that counts a user's queued and running interactive jobs across all queues and rejects new qsub -I requests over a limit.",
    event="queuejob", category="arrays-interactive",
    summary="Queue run limits only work when interactive jobs live in one queue. This hook counts interactive jobs wherever they are, so a user cannot open a dozen sessions across queues.",
    how=["Ignores batch submissions.",
         "Walks the server's jobs and counts those owned by the requestor with the interactive attribute set.",
         "Rejects the new session when the count has reached MAX_SESSIONS."],
    config=[("MAX_SESSIONS", 2, "Interactive jobs (queued or running) allowed per user."),
            ("EXEMPT_USERS", ["root"], "Users not subject to the limit.")],
    body='''
def main(e):
    job = e.job
    if not job.interactive or e.requestor in EXEMPT_USERS:
        e.accept()
    count = 0
    for other in pbs.server().jobs():
        if other.interactive and \\
                str(other.Job_Owner or "").split("@")[0] == e.requestor:
            count += 1
    if count >= MAX_SESSIONS:
        e.reject("You already have %d interactive job(s); the limit is %d. "
                 "Close one first (qdel)." % (count, MAX_SESSIONS))
    e.accept()
''',
    tests=[dict(name="batch", job={}, server={"jobs": [{"id": "1.s", "Job_Owner": "alice@x", "interactive": 1}, {"id": "2.s", "Job_Owner": "alice@x", "interactive": 1}]}, expect="accept"),
           dict(name="first session", job={"interactive": 1}, expect="accept"),
           dict(name="over", job={"interactive": 1}, server={"jobs": [{"id": "1.s", "Job_Owner": "alice@x", "interactive": 1}, {"id": "2.s", "Job_Owner": "alice@x", "interactive": 1}, {"id": "3.s", "Job_Owner": "bob@x", "interactive": 1}]}, expect="reject", match="already have 2")],
    caveats=["Walks the server's job list on each interactive submission."],
    keywords=["pbs limit interactive jobs per user", "pbs qsub -I sessions", "pbs interactive job count", "pbs max_run interactive"],
    related=["cap-interactive-walltime", "route-interactive-jobs", "kill-idle-interactive-jobs"],
),
dict(
    slug="kill-idle-interactive-jobs",
    title="End idle interactive PBS jobs",
    description="PBS exechost_periodic hook that tracks CPU time of interactive jobs on the node and deletes sessions that have used no CPU for a set period.",
    event="exechost_periodic", category="arrays-interactive", freq=300,
    summary="Interactive sessions left at a shell prompt overnight hold resources that nobody is using. This hook watches each interactive job's CPU time and ends sessions that have not advanced for a configurable period.",
    how=["For each interactive job whose primary MoM is this host, reads resources_used.cput.",
         "Remembers in a state file when each job's CPU time last increased.",
         "Deletes jobs idle for longer than IDLE_LIMIT_SECONDS and logs the action against the job."],
    config=[("IDLE_LIMIT_SECONDS", 7200, "Seconds without CPU progress before a session is ended."),
            ("MIN_CPU_DELTA", 2, "CPU seconds that count as activity between two checks."),
            ("STATE_FILE", "/var/spool/pbs/mom_priv/idle_interactive.json", "Where per-job progress is remembered."),
            ("DRY_RUN", False, "Log idle sessions without deleting them.")],
    imports="import json;import time",
    body='''
def main(e):
    now = time.time()
    try:
        with open(STATE_FILE) as fh:
            state = json.load(fh)
    except (IOError, OSError, ValueError):
        state = {}
    new_state = {}
    for jid in e.job_list.keys():
        job = e.job_list[jid]
        if not job.interactive or not job.in_ms_mom():
            continue
        try:
            cput = int(job.resources_used["cput"] or 0)
        except Exception:
            cput = 0
        last_cput, since = state.get(jid, [cput, now])
        if cput - last_cput >= MIN_CPU_DELTA:
            last_cput, since = cput, now
        new_state[jid] = [last_cput, since]
        if now - since > IDLE_LIMIT_SECONDS:
            pbs.logjobmsg(jid, "%s: interactive job idle for %d s%s"
                          % (e.hook_name, now - since,
                             "" if DRY_RUN else ", deleting"))
            if not DRY_RUN:
                job.delete()
    with open(STATE_FILE, "w") as fh:
        json.dump(new_state, fh)
    e.accept()
''',
    tests=[dict(name="first sighting", cfg={"STATE_FILE": "{tmp}/s.json"}, now=100000, job_list=[{"id": "5.s", "interactive": 1, "resources_used": {"cput": 10}}], expect="accept", check=["not jl['5.s']._delete", "'5.s' in read(tmp + '/s.json')"]),
           dict(name="idle too long", cfg={"STATE_FILE": "{tmp}/s.json"}, now=100000, files={"{tmp}/s.json": '{"5.s": [10, 90000]}'}, job_list=[{"id": "5.s", "interactive": 1, "resources_used": {"cput": 10}}], expect="accept", check=["jl['5.s']._delete", "'idle for 10000' in joblog"]),
           dict(name="active", cfg={"STATE_FILE": "{tmp}/s.json"}, now=100000, files={"{tmp}/s.json": '{"5.s": [10, 90000]}'}, job_list=[{"id": "5.s", "interactive": 1, "resources_used": {"cput": 500}}], expect="accept", check=["not jl['5.s']._delete"]),
           dict(name="batch ignored", cfg={"STATE_FILE": "{tmp}/s.json"}, now=100000, files={"{tmp}/s.json": '{"6.s": [10, 1]}'}, job_list=[{"id": "6.s", "resources_used": {"cput": 10}}], expect="accept", check=["not jl['6.s']._delete"])],
    caveats=["A session waiting on a long sleep or on I/O looks idle. Announce the policy and start with DRY_RUN.",
             "CPU time is only refreshed at MoM's polling interval, so keep the hook frequency at or above it."],
    keywords=["pbs idle interactive job kill", "pbs interactive session timeout", "pbs exechost_periodic job delete", "pbs idle gpu session"],
    related=["cap-interactive-walltime", "limit-interactive-sessions-per-user", "route-interactive-jobs"],
),
# --------------------------------------------------------------- hygiene
dict(
    slug="sanitize-job-name",
    title="Enforce a naming pattern for PBS jobs",
    description="PBS queuejob hook that rejects job names that are too long or contain characters outside a safe set, keeping qstat output and file names clean.",
    event="queuejob", category="hygiene",
    summary="Job names end up in output file names, accounting records and monitoring dashboards. Names with shell metacharacters or hundreds of characters break scripts that parse them.",
    how=["Reads Job_Name from the submission.",
         "Rejects names longer than MAX_LENGTH.",
         "Rejects names that do not match NAME_PATTERN."],
    config=[("MAX_LENGTH", 64, "Longest job name accepted."),
            ("NAME_PATTERN", r"^[A-Za-z0-9][A-Za-z0-9_.+=-]*$", "Regular expression a job name must match.")],
    imports="import re",
    body='''
def main(e):
    name = str(e.job.Job_Name) if e.job.Job_Name else ""
    if not name:
        e.accept()
    if len(name) > MAX_LENGTH:
        e.reject("Job name is %d characters; the limit is %d."
                 % (len(name), MAX_LENGTH))
    if not re.match(NAME_PATTERN, name):
        e.reject("Job name '%s' has characters that are not allowed. Use "
                 "letters, digits and _ . + = -" % name)
    e.accept()
''',
    tests=[dict(name="good", job={"Job_Name": "run_01.test"}, expect="accept"),
           dict(name="too long", job={"Job_Name": "x" * 100}, expect="reject", match="limit is 64"),
           dict(name="bad chars", job={"Job_Name": "my$(job)"}, expect="reject", match="not allowed")],
    keywords=["pbs job name restrictions", "pbs qsub -N validation", "pbs job name special characters", "pbs job name length"],
    related=["restrict-output-paths", "reject-duplicate-queued-jobs", "restrict-job-shell"],
),
dict(
    slug="restrict-output-paths",
    title="Reject PBS jobs whose output cannot be delivered",
    description="PBS queuejob hook that rejects jobs submitted from, or writing stdout and stderr to, node-local directories such as /tmp that MoM cannot deliver to.",
    event="queuejob", category="hygiene",
    summary="A job submitted from /tmp on a login node, or with -o pointing there, runs to completion and then loses its output because that path does not exist on the compute node. This hook catches the mistake at submission.",
    how=["Reads PBS_O_WORKDIR from the job's Variable_List and the paths in Output_Path and Error_Path.",
         "Strips the host: prefix from the output paths.",
         "Rejects if any of them is under a directory in LOCAL_ONLY_PREFIXES."],
    config=[("LOCAL_ONLY_PREFIXES", ["/tmp", "/var/tmp", "/dev/shm", "/run"], "Directories that are not shared between login and compute nodes."),
            ("CHECK_WORKDIR", True, "Also check the directory qsub was run from.")],
    body='''
def _local(path):
    for prefix in LOCAL_ONLY_PREFIXES:
        if path == prefix or path.startswith(prefix.rstrip("/") + "/"):
            return True
    return False


def main(e):
    job = e.job
    for label, value in (("-o", job.Output_Path), ("-e", job.Error_Path)):
        if not value:
            continue
        path = str(value).split(":", 1)[-1]
        if _local(path):
            e.reject("Output path %s %s is on node-local storage and cannot "
                     "be delivered. Use a shared filesystem." % (label, path))
    env = job.Variable_List
    if CHECK_WORKDIR and env and "PBS_O_WORKDIR" in env:
        workdir = str(env["PBS_O_WORKDIR"])
        if _local(workdir) and not (job.Output_Path and job.Error_Path):
            e.reject("You submitted from %s, which is node-local, so the job's "
                     "output could not be returned. Submit from a shared "
                     "directory or set -o and -e." % workdir)
    e.accept()
''',
    tests=[dict(name="shared", job={"Output_Path": "login001:/home/alice/out.txt"}, expect="accept"),
           dict(name="output in tmp", job={"Output_Path": "login001:/tmp/out.txt"}, expect="reject", match="node-local"),
           dict(name="submitted from tmp", job={"Variable_List": {"PBS_O_WORKDIR": "/tmp/work"}}, expect="reject", match="submitted from /tmp/work"),
           dict(name="tmpfoo is not tmp", job={"Variable_List": {"PBS_O_WORKDIR": "/tmpfoo"}}, expect="accept")],
    caveats=["Interactive jobs have no output files; add an exemption if users legitimately start them from /tmp."],
    keywords=["pbs job output missing", "pbs submit from /tmp", "pbs output_path undeliverable", "pbs stdout lost"],
    related=["join-output-by-default", "sanitize-job-name", "set-default-job-umask"],
),
dict(
    slug="restrict-mail-domains",
    title="Restrict PBS job mail to approved domains",
    description="PBS queuejob and modifyjob hook that rejects qsub -M addresses outside an allowed list of mail domains, so the cluster cannot be used to spam.",
    event="queuejob,modifyjob", category="hygiene",
    summary="qsub -M accepts any address, which turns a job array with mail enabled into a way to flood an external mailbox from your mail relay. This hook limits recipients to your own domains.",
    how=["Splits Mail_Users into addresses.",
         "Accepts bare user names (delivered locally) when ALLOW_LOCAL is True.",
         "Rejects any address whose domain is not in ALLOWED_DOMAINS, and lists with more than MAX_RECIPIENTS entries."],
    config=[("ALLOWED_DOMAINS", ["example.org"], "Mail domains jobs may send to (subdomains are included)."),
            ("ALLOW_LOCAL", True, "Accept addresses without a domain."),
            ("MAX_RECIPIENTS", 3, "Most addresses per job.")],
    body=SYSREQ + '''
def main(e):
    if _is_system(e) or not e.job.Mail_Users:
        e.accept()
    addrs = [a.strip() for a in str(e.job.Mail_Users).split(",") if a.strip()]
    if len(addrs) > MAX_RECIPIENTS:
        e.reject("Too many mail recipients (%d, limit %d)." % (len(addrs), MAX_RECIPIENTS))
    for addr in addrs:
        if "@" not in addr:
            if ALLOW_LOCAL:
                continue
            e.reject("Mail address '%s' has no domain." % addr)
        domain = addr.rsplit("@", 1)[1].lower()
        if not any(domain == d or domain.endswith("." + d) for d in ALLOWED_DOMAINS):
            e.reject("Job mail to '%s' is not allowed; use an address at %s."
                     % (addr, " or ".join(ALLOWED_DOMAINS)))
    e.accept()
''',
    tests=[dict(name="no mail", job={}, expect="accept"),
           dict(name="allowed", job={"Mail_Users": "alice@example.org,bob@hpc.example.org"}, expect="accept"),
           dict(name="external", job={"Mail_Users": "someone@elsewhere.test"}, expect="reject", match="example.org"),
           dict(name="lookalike domain", job={"Mail_Users": "x@notexample.org"}, expect="reject")],
    keywords=["pbs qsub -M restrict", "pbs job mail domain", "pbs mail spam array", "pbs mail_users hook"],
    related=["default-mail-address", "strip-subjob-mail-for-arrays", "sanitize-job-name"],
),
dict(
    slug="default-mail-address",
    title="Set a deliverable mail address on PBS jobs",
    description="PBS queuejob hook that sets Mail_Users to user@your-domain when a job asks for mail without -M, instead of the undeliverable user@submit-host.",
    event="queuejob", category="hygiene",
    summary="When a job requests mail but gives no address, PBS sends to the job owner at the submission host, which usually bounces on a cluster. This hook fills in an address that works.",
    how=["Acts only when Mail_Points requests mail and Mail_Users is empty.",
         "Builds the address from the requestor name and MAIL_DOMAIN, or looks it up in an optional alias file.",
         "Sets Mail_Users on the job."],
    config=[("MAIL_DOMAIN", "example.org", "Domain appended to the user name."),
            ("ALIAS_FILE", "", "Optional file of 'user address' lines that overrides the domain rule.")],
    body='''
def main(e):
    job = e.job
    points = str(job.Mail_Points) if job.Mail_Points else ""
    if not points or points == "n" or job.Mail_Users:
        e.accept()
    addr = "%s@%s" % (e.requestor, MAIL_DOMAIN)
    if ALIAS_FILE:
        try:
            with open(ALIAS_FILE) as fh:
                for line in fh:
                    parts = line.split()
                    if len(parts) == 2 and parts[0] == e.requestor:
                        addr = parts[1]
        except (IOError, OSError):
            pass
    job.Mail_Users = addr
    e.accept()
''',
    tests=[dict(name="mail requested", job={"Mail_Points": "ae"}, expect="accept", check=["str(job.Mail_Users) == 'alice@example.org'"]),
           dict(name="no mail requested", job={}, expect="accept", check=["job.Mail_Users is None"]),
           dict(name="explicit kept", job={"Mail_Points": "e", "Mail_Users": "a@b.org"}, expect="accept", check=["str(job.Mail_Users) == 'a@b.org'"]),
           dict(name="alias", cfg={"ALIAS_FILE": "{tmp}/a"}, files={"{tmp}/a": "alice alice.smith@example.org\n"}, job={"Mail_Points": "e"}, expect="accept", check=["str(job.Mail_Users) == 'alice.smith@example.org'"])],
    caveats=["PBS sends mail on job abort by default even when the user asked for none; this hook only fills the address when Mail_Points is set explicitly."],
    keywords=["pbs job mail bounces", "pbs default mail address", "pbs mail_users default", "pbs qsub -m no -M"],
    related=["restrict-mail-domains", "strip-subjob-mail-for-arrays", "default-project-from-group"],
),
dict(
    slug="strip-subjob-mail-for-arrays",
    title="Stop per-subjob mail from large PBS job arrays",
    description="PBS queuejob hook that removes the j mail option from job arrays above a size, so a 10,000 element array does not send 20,000 emails.",
    event="queuejob", category="hygiene",
    summary="With -m bej every subjob of an array sends its own begin and end mail. On a large array that floods the mail relay and gets the cluster's sender address blocklisted.",
    how=["Ignores jobs that are not arrays and arrays whose Mail_Points has no j.",
         "Counts the subjobs from the -J range.",
         "For arrays above MAX_SUBJOBS_WITH_MAIL, rewrites Mail_Points without the j flag so only the array itself sends mail."],
    config=[("MAX_SUBJOBS_WITH_MAIL", 20, "Largest array that may send mail for each subjob.")],
    imports="import re",
    body='''
def main(e):
    job = e.job
    points = str(job.Mail_Points) if job.Mail_Points else ""
    spec = str(job.array_indices_submitted) if job.array_indices_submitted else ""
    if not spec or "j" not in points:
        e.accept()
    m = re.match(r"^(\\d+)-(\\d+)(?::(\\d+))?", spec)
    count = 1
    if m:
        count = (int(m.group(2)) - int(m.group(1))) // int(m.group(3) or 1) + 1
    if count > MAX_SUBJOBS_WITH_MAIL:
        job.Mail_Points = points.replace("j", "") or "n"
        pbs.logmsg(pbs.LOG_DEBUG, "%s: removed per-subjob mail from %d-element "
                   "array of %s" % (e.hook_name, count, e.requestor))
    e.accept()
''',
    tests=[dict(name="small array keeps j", job={"Mail_Points": "aej", "array_indices_submitted": "1-10"}, expect="accept", check=["str(job.Mail_Points) == 'aej'"]),
           dict(name="large array stripped", job={"Mail_Points": "aej", "array_indices_submitted": "1-1000"}, expect="accept", check=["str(job.Mail_Points) == 'ae'", "'removed per-subjob mail' in log"]),
           dict(name="only j becomes n", job={"Mail_Points": "j", "array_indices_submitted": "1-1000"}, expect="accept", check=["str(job.Mail_Points) == 'n'"]),
           dict(name="not array", job={"Mail_Points": "aej"}, expect="accept", check=["str(job.Mail_Points) == 'aej'"])],
    caveats=["The j mail option for subjobs exists in PBS Professional 18 and later and in OpenPBS; on older versions there is nothing to strip."],
    keywords=["pbs job array email flood", "pbs -m j subjobs mail", "pbs mail_points array", "pbs too many emails"],
    related=["restrict-mail-domains", "default-mail-address", "cap-array-size"],
),
dict(
    slug="restrict-job-shell",
    title="Restrict the shells PBS jobs may request",
    description="PBS queuejob hook that rejects qsub -S values outside a list of installed shells, so jobs do not fail at start with an unhelpful exec error.",
    event="queuejob", category="hygiene",
    summary="A -S path that exists on the user's laptop or on the login node but not on the compute nodes makes the job die at start with no output. This hook checks the requested shell against what the compute image provides.",
    how=["Reads Shell_Path_List and splits it into path[@host] entries.",
         "Compares each path with ALLOWED_SHELLS.",
         "Rejects the job on the first path that is not listed."],
    config=[("ALLOWED_SHELLS", ["/bin/bash", "/bin/sh", "/bin/tcsh", "/bin/zsh", "/usr/bin/bash", "/usr/bin/python3"], "Interpreters present on the compute nodes.")],
    body='''
def main(e):
    shells = e.job.Shell_Path_List
    if not shells:
        e.accept()
    for entry in str(shells).split(","):
        path = entry.split("@", 1)[0].strip()
        if path and path not in ALLOWED_SHELLS:
            e.reject("Shell '%s' (qsub -S) is not available on the compute "
                     "nodes. Allowed: %s" % (path, ", ".join(ALLOWED_SHELLS)))
    e.accept()
''',
    tests=[dict(name="none", job={}, expect="accept"),
           dict(name="bash", job={"Shell_Path_List": "/bin/bash"}, expect="accept"),
           dict(name="host form", job={"Shell_Path_List": "/bin/bash@node001,/bin/sh"}, expect="accept"),
           dict(name="missing shell", job={"Shell_Path_List": "/opt/homebrew/bin/fish"}, expect="reject", match="fish")],
    keywords=["pbs qsub -S shell", "pbs job fails to start shell", "pbs shell_path_list", "pbs allowed shells"],
    related=["sanitize-job-name", "reject-dangerous-env-vars", "restrict-output-paths"],
),
dict(
    slug="reject-dangerous-env-vars",
    title="Reject PBS jobs that export LD_PRELOAD and similar",
    description="PBS queuejob hook that rejects jobs whose exported environment carries variables such as LD_PRELOAD or BASH_ENV that break programs on compute nodes.",
    event="queuejob", category="hygiene",
    summary="qsub -V from a remote desktop or wrapper session copies variables like LD_PRELOAD that point at libraries missing on the compute nodes, and every command in the job then prints errors or crashes. This hook names the variable so the user can unset it.",
    how=["Looks through the job's Variable_List for names in BLOCKED_VARS.",
         "Ignores entries with an empty value.",
         "Rejects the job and names the offending variables."],
    config=[("BLOCKED_VARS", ["LD_PRELOAD", "LD_AUDIT", "BASH_ENV", "ENV", "PROMPT_COMMAND"], "Variables that must not be exported into jobs."),
            ("EXEMPT_USERS", [], "Users allowed to export them.")],
    body='''
def main(e):
    env = e.job.Variable_List
    if not env or e.requestor in EXEMPT_USERS:
        e.accept()
    bad = [v for v in BLOCKED_VARS if v in env and str(env[v]) != ""]
    if bad:
        e.reject("The job exports %s, which breaks programs on the compute "
                 "nodes. Unset it before qsub, or do not use qsub -V."
                 % ", ".join(bad))
    e.accept()
''',
    tests=[dict(name="clean", job={"Variable_List": {"PATH": "/usr/bin"}}, expect="accept"),
           dict(name="ld_preload", job={"Variable_List": {"LD_PRELOAD": "/opt/vgl/libdlfaker.so"}}, expect="reject", match="LD_PRELOAD"),
           dict(name="empty value ok", job={"Variable_List": {"LD_PRELOAD": ""}}, expect="accept")],
    caveats=["This is a support aid, not a security control: the job runs as the user either way."],
    keywords=["pbs qsub -V ld_preload", "pbs job error ld.so object cannot be preloaded", "pbs variable_list filter", "pbs environment hygiene"],
    related=["cap-exported-environment-size", "restrict-job-shell", "export-site-variables-at-launch"],
),
]
