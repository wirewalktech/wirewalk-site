JSONL = '''
def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))
'''
MAILER = '''
def _mail(subject, body):
    """Send a plain-text mail through the local sendmail binary."""
    msg = "To: %s\\nSubject: %s\\n\\n%s\\n" % (MAIL_TO, subject, body)
    try:
        subprocess.run([SENDMAIL, "-t"], input=msg, universal_newlines=True,
                       timeout=20, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    except Exception as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot send mail: %s" % exc)
'''
RAPL = '''
def _rapl_joules():
    """Sum of the package energy counters in joules, or None without RAPL."""
    total, found = 0.0, False
    for path in glob.glob(RAPL_GLOB):
        try:
            with open(path) as fh:
                total += int(fh.read().strip()) / 1e6
            found = True
        except (IOError, OSError, ValueError):
            pass
    return total if found else None
'''

SCRIPTS = [
dict(
    slug="offline-node-on-failed-health-check",
    title="Run a health script from PBS MoM and offline bad nodes",
    description="PBS exechost_periodic hook that runs your node health script on a schedule, offlines the node when it fails and brings it back when it passes again.",
    event="exechost_periodic", category="health-load", freq=300, alarm=120,
    summary="Most sites already have a node health script; what is missing is the link to the scheduler. This hook runs the script from MoM, takes the node out of service on failure and returns it once the script passes, without touching nodes an admin offlined by hand.",
    how=["Runs HEALTH_SCRIPT with a timeout and reads its exit code and first line of output.",
         "On failure, sets the vnode offline with that line as the comment and records a marker file.",
         "On success, clears the offline state only if the marker shows this hook set it."],
    config=[("HEALTH_SCRIPT", "/opt/site/bin/node_health", "Executable that exits 0 when the node is healthy and prints a reason otherwise."),
            ("TIMEOUT", 60, "Seconds before the script is considered hung (which counts as a failure)."),
            ("MARKER", "/var/spool/pbs/mom_priv/health_offline", "File that remembers this hook offlined the node."),
            ("COMMENT_PREFIX", "health: ", "Prefix of the vnode comment."),
            ("AUTO_ONLINE", True, "Bring the node back when the script passes again.")],
    imports="import os;import subprocess",
    body=RUN + OFFLINE + '''
def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list or not os.access(HEALTH_SCRIPT, os.X_OK):
        e.accept()
    rc, out = _run([HEALTH_SCRIPT], TIMEOUT)
    if rc != 0:
        first = (out.strip().splitlines() or ["exit code %d" % rc])[0][:200]
        _offline(e, first)
        with open(MARKER, "w") as fh:
            fh.write(first + "\\n")
    elif AUTO_ONLINE and os.path.exists(MARKER):
        vn = e.vnode_list[me]
        vn.state = pbs.ND_FREE
        vn.comment = None
        os.unlink(MARKER)
        pbs.logmsg(pbs.LOG_DEBUG, "%s: %s healthy again, back online"
                   % (e.hook_name, me))
    e.accept()
''',
    tests=[dict(name="healthy", cfg={"HEALTH_SCRIPT": "{tmp}/bin/health", "MARKER": "{tmp}/marker"}, stubs={"health": "exit 0"}, expect="accept", check=["sets == []"]),
           dict(name="fails", cfg={"HEALTH_SCRIPT": "{tmp}/bin/health", "MARKER": "{tmp}/marker"}, stubs={"health": "echo 'scratch not mounted'; exit 1"}, expect="accept",
                check=["vnl['node001'].state == pbs.ND_OFFLINE", "vnl['node001'].comment == 'health: scratch not mounted'", "os.path.exists(tmp + '/marker')"]),
           dict(name="recovers", cfg={"HEALTH_SCRIPT": "{tmp}/bin/health", "MARKER": "{tmp}/marker"}, files={"{tmp}/marker": "x"}, stubs={"health": "exit 0"}, expect="accept",
                check=["vnl['node001'].state == pbs.ND_FREE", "not os.path.exists(tmp + '/marker')", "'back online' in log"]),
           dict(name="no script", cfg={"HEALTH_SCRIPT": "{tmp}/bin/missing", "MARKER": "{tmp}/marker"}, expect="accept", check=["sets == []"])],
    caveats=["Setting state to free from a hook clears the offline bit; if an admin offlined the node while the marker file existed, the hook will bring it back. Remove the marker when you take over a node by hand.",
             "Confirm on a test node that your PBS version applies vnode state changes made in exechost_periodic hooks."],
    keywords=["pbs node health check hook", "pbs exechost_periodic offline node", "pbs automatic node offline", "pbs nhc integration"],
    related=["check-filesystems-before-job", "publish-scratch-free-space", "check-memory-errors"],
),
dict(
    slug="publish-scratch-free-space",
    title="Publish free local scratch space as a PBS resource",
    description="PBS exechost_periodic hook that measures free space on the node's local scratch filesystem, publishes it as a resource and offlines nearly full nodes.",
    event="exechost_periodic", category="health-load", freq=300,
    summary="Jobs that need local scratch fail when they land on a node whose disk is full of someone else's leftovers. Publishing the free space lets jobs ask for it and lets you see which nodes need cleaning.",
    how=["Calls statvfs on SCRATCH_PATH.",
         "Sets resources_available.local_scratch_free on the local vnode, in whole megabytes.",
         "Offlines the node when free space is below MIN_FREE_GB and OFFLINE_WHEN_LOW is True."],
    config=[("SCRATCH_PATH", "/local/scratch", "Filesystem to measure."),
            ("MIN_FREE_GB", 5, "Below this much free space the node is considered unusable."),
            ("OFFLINE_WHEN_LOW", False, "Take the node offline when it is below the minimum."),
            ("COMMENT_PREFIX", "scratch: ", "Prefix of the vnode comment set when the node is offlined.")],
    custom=["local_scratch_free"], imports="import os",
    body=OFFLINE + '''
def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    try:
        st = os.statvfs(SCRATCH_PATH)
    except OSError:
        e.accept()
    free_mb = st.f_bavail * st.f_frsize // (1024 * 1024)
    e.vnode_list[me].resources_available["local_scratch_free"] = \\
        pbs.size("%dmb" % free_mb)
    if OFFLINE_WHEN_LOW and free_mb < MIN_FREE_GB * 1024:
        _offline(e, "only %d MB free on %s" % (free_mb, SCRATCH_PATH))
    e.accept()
''',
    tests=[dict(name="published", cfg={"SCRATCH_PATH": "{tmp}"}, expect="accept", check=["str(vnl['node001'].resources_available['local_scratch_free']).endswith('mb')", "vnl['node001'].state is None"]),
           dict(name="low space offlines", cfg={"SCRATCH_PATH": "{tmp}", "OFFLINE_WHEN_LOW": True, "MIN_FREE_GB": 10 ** 9}, expect="accept", check=["vnl['node001'].state == pbs.ND_OFFLINE", "'scratch: only' in vnl['node001'].comment"]),
           dict(name="path missing", cfg={"SCRATCH_PATH": "{tmp}/none"}, expect="accept", check=["sets == []"])],
    caveats=["The value is a snapshot, not a reservation: two jobs can both be placed on a node because each saw enough free space."],
    keywords=["pbs local scratch resource", "pbs disk space custom resource", "pbs exechost_periodic resources_available", "pbs node disk full"],
    related=["create-job-scratch-dir", "clean-old-scratch-at-startup", "offline-node-on-failed-health-check"],
),
dict(
    slug="check-memory-errors",
    title="Offline PBS nodes with uncorrectable memory errors",
    description="PBS exechost_periodic hook that reads the kernel EDAC counters and offlines the node when uncorrectable errors appear or correctable errors pile up.",
    event="exechost_periodic", category="health-load", freq=600,
    summary="A failing DIMM first shows as a rising count of corrected errors and then as uncorrected ones that crash jobs or corrupt results. This hook watches the EDAC counters and removes the node before users notice.",
    how=["Sums ue_count and ce_count over all memory controllers under the EDAC sysfs directory.",
         "Offlines the node if any uncorrectable error is present.",
         "Offlines the node if correctable errors exceed MAX_CORRECTABLE since boot."],
    config=[("EDAC_GLOB", "/sys/devices/system/edac/mc/mc*", "Glob of memory controller directories."),
            ("MAX_CORRECTABLE", 1000, "Correctable errors since boot that trigger an offline."),
            ("COMMENT_PREFIX", "memory: ", "Prefix of the vnode comment set when the node is offlined.")],
    imports="import glob;import os",
    body=OFFLINE + '''
def _count(name):
    total = 0
    for mc in glob.glob(EDAC_GLOB):
        try:
            with open(os.path.join(mc, name)) as fh:
                total += int(fh.read().strip() or 0)
        except (IOError, OSError, ValueError):
            pass
    return total


def main(e):
    ue, ce = _count("ue_count"), _count("ce_count")
    if ue > 0:
        _offline(e, "%d uncorrectable memory errors" % ue)
    elif ce > MAX_CORRECTABLE:
        _offline(e, "%d correctable memory errors since boot" % ce)
    e.accept()
''',
    tests=[dict(name="clean", cfg={"EDAC_GLOB": "{tmp}/mc*"}, files={"{tmp}/mc0/ue_count": "0\n", "{tmp}/mc0/ce_count": "3\n"}, expect="accept", check=["sets == []"]),
           dict(name="uncorrectable", cfg={"EDAC_GLOB": "{tmp}/mc*"}, files={"{tmp}/mc0/ue_count": "0\n", "{tmp}/mc1/ue_count": "2\n"}, expect="accept", check=["vnl['node001'].state == pbs.ND_OFFLINE", "'2 uncorrectable' in vnl['node001'].comment"]),
           dict(name="many correctable", cfg={"EDAC_GLOB": "{tmp}/mc*"}, files={"{tmp}/mc0/ue_count": "0\n", "{tmp}/mc0/ce_count": "5000\n"}, expect="accept", check=["'correctable' in vnl['node001'].comment"]),
           dict(name="no edac", cfg={"EDAC_GLOB": "{tmp}/none*"}, expect="accept", check=["sets == []"])],
    caveats=["EDAC counters exist only when the platform's EDAC driver is loaded; on nodes without it the hook does nothing.",
             "Counters reset at boot, so a node rebooted and returned to service starts from zero."],
    keywords=["pbs memory errors offline node", "pbs edac hook", "pbs ecc dimm failure", "pbs node health memory"],
    related=["offline-node-on-failed-health-check", "verify-node-memory-at-startup", "publish-gpu-health"],
),
dict(
    slug="check-infiniband-link",
    title="Offline PBS nodes whose InfiniBand link is down",
    description="PBS exechost_periodic hook that reads InfiniBand port state from sysfs, publishes an ib_ok resource and offlines nodes whose ports are not ACTIVE.",
    event="exechost_periodic", category="health-load", freq=300,
    summary="A node with a dead fabric port still runs serial jobs but hangs every MPI job that includes it. This hook checks the port state and takes the node out of the pool for multi-node work.",
    how=["Reads the state file of every port matched by PORT_GLOB.",
         "Counts ports in the ACTIVE state and compares with MIN_ACTIVE_PORTS.",
         "Sets resources_available.ib_ok and, if OFFLINE is True, offlines the node when too few ports are active."],
    config=[("PORT_GLOB", "/sys/class/infiniband/*/ports/*/state", "sysfs files holding the port state, for example '4: ACTIVE'."),
            ("MIN_ACTIVE_PORTS", 1, "Ports that must be ACTIVE."),
            ("OFFLINE", True, "Offline the node when the requirement is not met."),
            ("COMMENT_PREFIX", "ib: ", "Prefix of the vnode comment set when the node is offlined.")],
    custom=["ib_ok"], imports="import glob",
    body=OFFLINE + '''
def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    paths = glob.glob(PORT_GLOB)
    if not paths:
        e.accept()  # no InfiniBand hardware on this node
    active = 0
    for path in paths:
        try:
            with open(path) as fh:
                if "ACTIVE" in fh.read():
                    active += 1
        except (IOError, OSError):
            pass
    ok = active >= MIN_ACTIVE_PORTS
    e.vnode_list[me].resources_available["ib_ok"] = ok
    if not ok and OFFLINE:
        _offline(e, "%d of %d InfiniBand ports active" % (active, len(paths)))
    e.accept()
''',
    tests=[dict(name="active", cfg={"PORT_GLOB": "{tmp}/ib/*/ports/*/state"}, files={"{tmp}/ib/mlx5_0/ports/1/state": "4: ACTIVE\n"}, expect="accept", check=["bool(vnl['node001'].resources_available['ib_ok'])", "vnl['node001'].state is None"]),
           dict(name="down", cfg={"PORT_GLOB": "{tmp}/ib/*/ports/*/state"}, files={"{tmp}/ib/mlx5_0/ports/1/state": "1: DOWN\n"}, expect="accept", check=["not bool(vnl['node001'].resources_available['ib_ok'])", "vnl['node001'].state == pbs.ND_OFFLINE"]),
           dict(name="no hardware", cfg={"PORT_GLOB": "{tmp}/none/*"}, expect="accept", check=["sets == []"])],
    caveats=["An ACTIVE port can still have a degraded width or speed; check rate and symbol errors in your health script if that matters."],
    keywords=["pbs infiniband link down", "pbs mpi job hangs bad node", "pbs ib port check hook", "pbs node fabric health"],
    related=["offline-node-on-failed-health-check", "check-filesystems-before-job", "check-clock-drift"],
),
dict(
    slug="check-clock-drift",
    title="Offline PBS nodes whose clock has drifted",
    description="PBS exechost_periodic hook that asks chrony for the node's time offset and offlines the node when it exceeds a threshold or chrony does not answer.",
    event="exechost_periodic", category="health-load", freq=900,
    summary="Clock drift breaks Kerberos tickets, confuses parallel filesystems and makes build tools rebuild everything. This hook checks the offset reported by chrony and removes badly drifted nodes.",
    how=["Runs chronyc tracking and parses the 'System time' line.",
         "Compares the absolute offset in seconds with MAX_OFFSET_SECONDS.",
         "Offlines the node when the offset is too large, or when chrony cannot be queried and REQUIRE_CHRONY is True."],
    config=[("CHRONYC", "/usr/bin/chronyc", "Path to chronyc."),
            ("MAX_OFFSET_SECONDS", 1.0, "Largest tolerated offset from NTP time."),
            ("REQUIRE_CHRONY", False, "Treat an unreachable chronyd as a failure."),
            ("COMMENT_PREFIX", "clock: ", "Prefix of the vnode comment set when the node is offlined.")],
    imports="import re;import subprocess",
    body=RUN + OFFLINE + '''
def main(e):
    rc, out = _run([CHRONYC, "tracking"], 15)
    m = re.search(r"System time\\s*:\\s*([0-9.]+) seconds", out) if rc == 0 else None
    if m is None:
        if REQUIRE_CHRONY:
            _offline(e, "chronyd does not answer")
        e.accept()
    offset = float(m.group(1))
    if offset > MAX_OFFSET_SECONDS:
        _offline(e, "clock is %.3f s off" % offset)
    e.accept()
''',
    tests=[dict(name="in sync", cfg={"CHRONYC": "{tmp}/bin/chronyc"}, stubs={"chronyc": "echo 'Reference ID    : 0A000001 (ntp1)'; echo 'System time     : 0.000012345 seconds fast of NTP time'"}, expect="accept", check=["sets == []"]),
           dict(name="drifted", cfg={"CHRONYC": "{tmp}/bin/chronyc"}, stubs={"chronyc": "echo 'System time     : 37.412000000 seconds slow of NTP time'"}, expect="accept", check=["vnl['node001'].state == pbs.ND_OFFLINE", "'37.412' in vnl['node001'].comment"]),
           dict(name="chrony down tolerated", cfg={"CHRONYC": "{tmp}/bin/chronyc"}, stubs={"chronyc": "echo '506 Cannot talk to daemon'; exit 1"}, expect="accept", check=["sets == []"]),
           dict(name="chrony required", cfg={"CHRONYC": "{tmp}/bin/chronyc", "REQUIRE_CHRONY": True}, stubs={"chronyc": "exit 1"}, expect="accept", check=["vnl['node001'].state == pbs.ND_OFFLINE"])],
    keywords=["pbs node clock drift", "pbs chrony check", "pbs time sync node health", "pbs kerberos clock skew jobs fail"],
    related=["offline-node-on-failed-health-check", "check-infiniband-link", "check-memory-errors"],
),
dict(
    slug="detect-load-without-jobs",
    title="Flag PBS nodes that are busy but run no jobs",
    description="PBS exechost_periodic hook that compares the node's load average with the jobs MoM knows about and logs nodes with high load and no jobs.",
    event="exechost_periodic", category="health-load", freq=300,
    summary="A node with a load of 40 and no jobs is running something that escaped the batch system: leftover processes, a user logged in over ssh, or a runaway daemon. The next job placed there will run slowly for no visible reason.",
    how=["Reads the 5-minute load average from /proc/loadavg.",
         "Counts the jobs in the event's job list.",
         "When load is above IDLE_LOAD_LIMIT with no jobs, logs a warning and publishes load_ok=False; otherwise publishes load_ok=True."],
    config=[("IDLE_LOAD_LIMIT", 2.0, "Load average a node with no jobs should stay under."),
            ("LOADAVG", "/proc/loadavg", "File to read the load average from.")],
    custom=["load_ok"],
    body='''
def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    try:
        with open(LOADAVG) as fh:
            load5 = float(fh.read().split()[1])
    except (IOError, OSError, ValueError, IndexError):
        e.accept()
    busy_without_jobs = len(e.job_list.keys()) == 0 and load5 > IDLE_LOAD_LIMIT
    e.vnode_list[me].resources_available["load_ok"] = not busy_without_jobs
    if busy_without_jobs:
        pbs.logmsg(pbs.LOG_WARNING, "%s: %s has load %.1f but no jobs"
                   % (e.hook_name, me, load5))
    e.accept()
''',
    tests=[dict(name="idle and quiet", cfg={"LOADAVG": "{tmp}/loadavg"}, files={"{tmp}/loadavg": "0.01 0.05 0.10 1/300 1234\n"}, expect="accept", check=["bool(vnl['node001'].resources_available['load_ok'])", "log == ''"]),
           dict(name="busy without jobs", cfg={"LOADAVG": "{tmp}/loadavg"}, files={"{tmp}/loadavg": "40.0 38.5 30.0 41/300 1234\n"}, expect="accept", check=["not bool(vnl['node001'].resources_available['load_ok'])", "'load 38.5 but no jobs' in log"]),
           dict(name="busy with jobs", cfg={"LOADAVG": "{tmp}/loadavg"}, files={"{tmp}/loadavg": "40.0 38.5 30.0 41/300 1234\n"}, job_list=[{"id": "9.s"}], expect="accept", check=["bool(vnl['node001'].resources_available['load_ok'])"])],
    caveats=["Just after a large job ends the 5-minute average is still high; expect one warning per node then, or raise the hook frequency interval."],
    keywords=["pbs node high load no jobs", "pbs stray processes detect", "pbs load average hook", "pbs slow node diagnose"],
    related=["kill-stray-user-processes", "offline-node-on-failed-health-check", "publish-scratch-free-space"],
),
dict(
    slug="publish-kernel-version",
    title="Publish each PBS node's kernel version as a resource",
    description="PBS exechost_startup hook that sets a kernel_version resource on the vnode from uname when MoM starts, so mixed-kernel rollouts can be tracked or selected.",
    event="exechost_startup", category="health-load",
    summary="During a rolling kernel or driver update some nodes run the old image and some the new. A resource carrying the kernel release lets you list who is on what and lets a job select the version it was built for.",
    how=["Reads the kernel release from os.uname().",
         "Sets resources_available.kernel_version on the local vnode.",
         "Logs the value once at MoM start."],
    config=[("STRIP_ARCH", True, "Drop the trailing architecture, for example .x86_64, from the value.")],
    custom=["kernel_version"], imports="import os",
    body='''
def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    release = os.uname().release
    if STRIP_ARCH:
        for arch in (".x86_64", ".aarch64", ".ppc64le"):
            if release.endswith(arch):
                release = release[:-len(arch)]
    e.vnode_list[me].resources_available["kernel_version"] = release
    pbs.logmsg(pbs.LOG_DEBUG, "%s: %s kernel %s" % (e.hook_name, me, release))
    e.accept()
''',
    tests=[dict(name="set", expect="accept", check=["vnl['node001'].resources_available['kernel_version'] != ''", "'kernel' in log"]),
           dict(name="other host name", local_node="node999", vnodes=[{"name": "node001"}], expect="accept", check=["sets == []"])],
    keywords=["pbs kernel version resource", "pbs rolling update nodes", "pbs exechost_startup custom resource", "pbs select nodes by os version"],
    related=["detect-gpu-count-at-startup", "verify-node-memory-at-startup", "publish-scratch-free-space"],
),
dict(
    slug="verify-node-memory-at-startup",
    title="Offline PBS nodes that boot with missing memory",
    description="PBS exechost_startup hook that compares MemTotal with the expected size for the node type when MoM starts and offlines nodes that lost a DIMM.",
    event="exechost_startup", category="health-load",
    summary="A node that trains out a bad DIMM at boot comes up looking healthy with less memory than its peers, and jobs sized for the node type then fail or swap. This hook catches the shortfall at MoM start.",
    how=["Reads MemTotal from /proc/meminfo.",
         "Finds the expected size for this host from the first matching name pattern.",
         "Offlines the node if the total is more than TOLERANCE_PERCENT below the expected value."],
    config=[("EXPECTED_GB", [[r"^gpu", 512], [r"^himem", 1024], [r".*", 256]], "Ordered list of [host name regex, expected memory in GB]."),
            ("TOLERANCE_PERCENT", 5, "Shortfall allowed for firmware and kernel reservations."),
            ("MEMINFO", "/proc/meminfo", "File to read MemTotal from."),
            ("COMMENT_PREFIX", "memsize: ", "Prefix of the vnode comment set when the node is offlined.")],
    imports="import re",
    body=OFFLINE + '''
def main(e):
    me = pbs.get_local_nodename()
    total_gb = None
    try:
        with open(MEMINFO) as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    total_gb = int(line.split()[1]) / 1048576.0
    except (IOError, OSError, ValueError, IndexError):
        pass
    if total_gb is None:
        e.accept()
    for pattern, expected in EXPECTED_GB:
        if re.search(pattern, me):
            if total_gb < expected * (100 - TOLERANCE_PERCENT) / 100.0:
                _offline(e, "%.0f GB present, %d GB expected" % (total_gb, expected))
            break
    e.accept()
''',
    tests=[dict(name="full memory", cfg={"MEMINFO": "{tmp}/meminfo"}, files={"{tmp}/meminfo": "MemTotal:       263000000 kB\nMemFree: 1 kB\n"}, expect="accept", check=["sets == []"]),
           dict(name="dimm missing", cfg={"MEMINFO": "{tmp}/meminfo"}, files={"{tmp}/meminfo": "MemTotal:       230000000 kB\n"}, expect="accept", check=["vnl['node001'].state == pbs.ND_OFFLINE", "'256 GB expected' in vnl['node001'].comment"]),
           dict(name="node type pattern", local_node="gpu007", vnodes=[{"name": "gpu007"}], cfg={"MEMINFO": "{tmp}/meminfo"}, files={"{tmp}/meminfo": "MemTotal:       263000000 kB\n"}, expect="accept", check=["vnl['gpu007'].state == pbs.ND_OFFLINE"])],
    keywords=["pbs node missing memory", "pbs dimm failure detect", "pbs exechost_startup offline", "pbs memtotal check"],
    related=["check-memory-errors", "publish-kernel-version", "detect-gpu-count-at-startup"],
),
dict(
    slug="flag-oom-killed-jobs",
    title="Record when the kernel OOM killer hit a PBS job",
    description="PBS execjob_epilogue hook that reads the job's cgroup memory.events and logs a clear out-of-memory message against jobs the kernel OOM killer touched.",
    event="execjob_epilogue", category="health-load",
    summary="A job killed for memory usually just shows exit status 137 and the user assumes the node crashed. The cgroup keeps a count of OOM kills, and this hook turns that count into a message in the job's log and, optionally, its stderr.",
    how=["Builds the path of the job's cgroup memory.events file from a template.",
         "Reads the oom_kill counter.",
         "If it is above zero, logs a message against the job and appends a line to the job's stderr file on the primary host."],
    config=[("EVENTS_TEMPLATE", "/sys/fs/cgroup/pbs_jobs.service/jobid/{jobid}/memory.events", "Path of memory.events for a job; {jobid} is replaced. Adjust to your cgroup layout."),
            ("WRITE_TO_STDERR", True, "Also tell the user in the job's stderr file.")],
    imports="import os",
    body=RL + '''
def main(e):
    job = e.job
    jid = str(job.id)
    kills = 0
    try:
        with open(EVENTS_TEMPLATE.format(jobid=jid)) as fh:
            for line in fh:
                parts = line.split()
                if len(parts) == 2 and parts[0] == "oom_kill":
                    kills = int(parts[1])
    except (IOError, OSError, ValueError):
        e.accept()
    if kills <= 0:
        e.accept()
    msg = ("out of memory on %s: the kernel killed %d process(es) of this job "
           "(requested mem=%s)" % (pbs.get_local_nodename(), kills,
                                   _rl(job, "mem")))
    pbs.logjobmsg(jid, "%s: %s" % (e.hook_name, msg))
    path = job.stderr_file() if job.in_ms_mom() else None
    if WRITE_TO_STDERR and path and os.path.isfile(path):
        try:
            with open(path, "a") as fh:
                fh.write("\\nPBS: " + msg + "\\n")
        except (IOError, OSError):
            pass
    e.accept()
''',
    tests=[dict(name="oom", cfg={"EVENTS_TEMPLATE": "{tmp}/cg/{jobid}/memory.events"}, files={"{tmp}/cg/123.pbs-server/memory.events": "low 0\nhigh 0\nmax 12\noom 3\noom_kill 2\n", "{tmp}/err": ""}, job={"_stderr": "{tmp}/err", "Resource_List": {"mem": "4gb"}}, expect="accept",
                check=["'killed 2 process' in joblog", "'requested mem=4gb' in read(tmp + '/err')"]),
           dict(name="no oom", cfg={"EVENTS_TEMPLATE": "{tmp}/cg/{jobid}/memory.events"}, files={"{tmp}/cg/123.pbs-server/memory.events": "oom 0\noom_kill 0\n"}, job={}, expect="accept", check=["joblog == ''"]),
           dict(name="no cgroup", cfg={"EVENTS_TEMPLATE": "{tmp}/cg/{jobid}/memory.events"}, job={}, expect="accept", check=["joblog == ''"])],
    caveats=["The default path assumes cgroup v2 with the PBS cgroups hook's systemd layout; check where your job cgroups live and that the cgroup still exists when the epilogue runs.",
             "The hook must be ordered before the cgroups hook's own epilogue cleanup."],
    keywords=["pbs job oom killed", "pbs exit status 137", "pbs cgroup memory.events", "pbs job out of memory message"],
    related=["append-usage-summary-to-job-output", "require-memory-request", "snapshot-processes-before-kill"],
),
# ------------------------------------------------------------ audit/notify
dict(
    slug="log-submissions-as-json",
    title="Log every PBS job submission as a JSON line",
    description="PBS queuejob hook that appends one JSON record per submission, with user, host, queue and requested resources, to a file your log pipeline can ingest.",
    event="queuejob", category="audit-notify", order=900,
    summary="The accounting log records jobs once they are queued, in a format that needs a parser, and says nothing about rejected submissions that came before. A JSON line per accepted submission is easy to ship to a log platform and to search.",
    how=["Collects requestor, host, queue, job name, project, account and the resource list.",
         "Appends the record as one JSON line to LOG_FILE.",
         "Always accepts; a logging failure is written to the server log and does not block the job."],
    config=[("LOG_FILE", "/var/spool/pbs/site/submissions.jsonl", "File to append to, on the server host."),
            ("INCLUDE_ENV_NAMES", False, "Also record the names (not values) of exported environment variables.")],
    imports="import json;import time",
    body=JSONL + '''
def main(e):
    job = e.job
    record = {
        "ts": int(time.time()),
        "user": e.requestor,
        "host": e.requestor_host,
        "queue": str(job.queue) if job.queue else "",
        "name": str(job.Job_Name or ""),
        "project": str(job.project or ""),
        "account": str(job.Account_Name or ""),
        "interactive": bool(job.interactive),
        "array": str(job.array_indices_submitted or ""),
        "resources": dict((k, str(job.Resource_List[k]))
                          for k in job.Resource_List.keys()),
    }
    if INCLUDE_ENV_NAMES and job.Variable_List:
        record["env_names"] = sorted(job.Variable_List.keys())
    _append(LOG_FILE, record)
    e.accept()
''',
    tests=[dict(name="record written", cfg={"LOG_FILE": "{tmp}/sub.jsonl"}, now=1800000000, job={"queue": "workq", "Job_Name": "run1", "Resource_List": {"select": "1:ncpus=4", "walltime": "01:00:00"}}, expect="accept",
                check=["'\"user\": \"alice\"' in read(tmp + '/sub.jsonl')", "'\"walltime\": \"01:00:00\"' in read(tmp + '/sub.jsonl')", "read(tmp + '/sub.jsonl').count('\\n') == 1"]),
           dict(name="log dir missing", cfg={"LOG_FILE": "{tmp}/nodir/sub.jsonl"}, job={}, expect="accept", check=["'cannot write' in log"])],
    caveats=["Give the hook a high order number so it runs after the hooks that reject or modify jobs and records what was actually accepted.",
             "The job ID is not known yet in a queuejob hook; join on user, name and timestamp, or use the accounting Q record for the ID."],
    keywords=["pbs submission log json", "pbs audit job submissions", "pbs queuejob logging hook", "pbs who submitted what"],
    related=["write-job-end-record", "audit-qalter-changes", "audit-qmgr-changes"],
),
dict(
    slug="audit-qalter-changes",
    title="Audit every qalter change to PBS jobs",
    description="PBS modifyjob hook that logs who changed which job attribute from what to what, as JSON lines, for every qalter that reaches the server.",
    event="modifyjob", category="audit-notify", order=900,
    summary="When a job's limits or account change after submission, the accounting log tells you that an alter happened but not clearly who asked for what. This hook writes old and new values side by side.",
    how=["Skips changes made by the scheduler and MoM unless LOG_SYSTEM is True.",
         "Compares each watched attribute and each resource in the request with the job's current value.",
         "Appends one JSON line listing the differences."],
    config=[("LOG_FILE", "/var/spool/pbs/site/qalter_audit.jsonl", "File to append to, on the server host."),
            ("WATCHED", ["Account_Name", "project", "Priority", "Hold_Types", "Execution_Time", "Job_Name", "Mail_Users", "depend"], "Job attributes to compare."),
            ("LOG_SYSTEM", False, "Also log changes requested by the server, scheduler and MoM.")],
    imports="import json;import time",
    body=JSONL + SYSREQ + '''
def main(e):
    if _is_system(e) and not LOG_SYSTEM:
        e.accept()
    new, old = e.job, e.job_o
    changes = {}
    for attr in WATCHED:
        val = getattr(new, attr)
        if val is not None and str(val) != str(getattr(old, attr)):
            changes[attr] = [str(getattr(old, attr)), str(val)]
    for res in new.Resource_List.keys():
        before = old.Resource_List[res]
        after = new.Resource_List[res]
        if str(before) != str(after):
            changes["Resource_List." + res] = [str(before), str(after)]
    if changes:
        _append(LOG_FILE, {"ts": int(time.time()), "job": str(old.id),
                           "by": e.requestor, "from_host": e.requestor_host,
                           "owner": str(old.Job_Owner or ""), "changes": changes})
    e.accept()
''',
    tests=[dict(name="walltime change logged", cfg={"LOG_FILE": "{tmp}/a.jsonl"}, requestor="root", job={"Resource_List": {"walltime": "10:00:00"}}, job_o={"Job_Owner": "alice@login001", "Resource_List": {"walltime": "01:00:00"}}, expect="accept",
                check=["'\"Resource_List.walltime\": [\"01:00:00\", \"10:00:00\"]' in read(tmp + '/a.jsonl')", "'\"by\": \"root\"' in read(tmp + '/a.jsonl')"]),
           dict(name="scheduler skipped", cfg={"LOG_FILE": "{tmp}/a.jsonl"}, requestor="Scheduler", job={"Resource_List": {"walltime": "10:00:00"}}, job_o={"Resource_List": {"walltime": "01:00:00"}}, expect="accept", check=["read(tmp + '/a.jsonl') == ''"]),
           dict(name="attribute change", cfg={"LOG_FILE": "{tmp}/a.jsonl"}, job={"Account_Name": "proj999"}, job_o={"Account_Name": "proj123"}, expect="accept", check=["'proj999' in read(tmp + '/a.jsonl')"])],
    caveats=["The record is written when the request passes this hook; a later hook or the server can still refuse the change. Order it last."],
    keywords=["pbs qalter audit", "pbs who changed job", "pbs modifyjob logging", "pbs job attribute change history"],
    related=["log-submissions-as-json", "audit-qmgr-changes", "restrict-qalter-walltime-increase"],
),
dict(
    slug="audit-qmgr-changes",
    title="Audit qmgr configuration changes on the PBS server",
    description="PBS management hook that logs each qmgr create, delete, set and unset with the requestor, object and new values, as JSON lines for change tracking.",
    event="management", category="audit-notify",
    summary="A queue limit changes and nobody remembers who did it or what it was before. This hook records every configuration command the server processes, so changes can be traced and reviewed.",
    how=["Receives the management event for each qmgr operation.",
         "Records the command, object type, object name, requestor and the attribute list.",
         "Appends the record to LOG_FILE and skips read-only commands such as list and print."],
    config=[("LOG_FILE", "/var/spool/pbs/site/qmgr_audit.jsonl", "File to append to, on the server host."),
            ("SKIP_COMMANDS", ["MGR_CMD_LIST", "MGR_CMD_PRINT"], "Commands not worth recording.")],
    imports="import json;import time",
    body=JSONL + '''
def main(e):
    m = e.management
    cmd = pbs.REVERSE_MGR_CMDS.get(m.cmd, str(m.cmd))
    if cmd in SKIP_COMMANDS:
        e.accept()
    attrs = []
    for a in m.attribs or []:
        name = a.name if not a.resource else "%s.%s" % (a.name, a.resource)
        attrs.append({"name": name, "value": str(a.value),
                      "op": pbs.REVERSE_BATCH_OPS.get(a.op, str(a.op))})
    _append(LOG_FILE, {
        "ts": int(time.time()), "by": e.requestor, "from_host": e.requestor_host,
        "cmd": cmd, "objtype": pbs.REVERSE_MGR_OBJS.get(m.objtype, str(m.objtype)),
        "objname": str(m.objname), "reply_code": m.reply_code, "attribs": attrs})
    e.accept()
''',
    tests=[dict(name="set logged", cfg={"LOG_FILE": "{tmp}/q.jsonl"}, requestor="root", management={"cmd": "MGR_CMD_SET", "objtype": "MGR_OBJ_QUEUE", "objname": "workq", "attribs": [{"name": "resources_max", "resource": "walltime", "value": "48:00:00"}]}, expect="accept",
                check=["'\"cmd\": \"MGR_CMD_SET\"' in read(tmp + '/q.jsonl')", "'resources_max.walltime' in read(tmp + '/q.jsonl')", "'MGR_OBJ_QUEUE' in read(tmp + '/q.jsonl')"]),
           dict(name="list skipped", cfg={"LOG_FILE": "{tmp}/q.jsonl"}, management={"cmd": "MGR_CMD_LIST", "objtype": "MGR_OBJ_SERVER"}, expect="accept", check=["read(tmp + '/q.jsonl') == ''"])],
    caveats=["The management event is part of current OpenPBS; PBS Professional releases before it was added will refuse to create the hook.",
             "The event fires after the server has processed the request, so reply_code tells you whether the change was applied."],
    keywords=["pbs qmgr audit log", "pbs management hook", "pbs who changed queue settings", "pbs configuration change tracking"],
    related=["audit-qalter-changes", "log-node-state-changes", "log-submissions-as-json"],
),
dict(
    slug="log-node-state-changes",
    title="Log PBS node state transitions",
    description="PBS modifyvnode hook that records every vnode state change with old state, new state and comment as JSON lines, giving a history of node availability.",
    event="modifyvnode", category="audit-notify",
    summary="pbsnodes shows what state a node is in now, not when it went down or how often it flaps. This hook keeps a timeline of state changes that you can graph or search.",
    how=["Compares the vnode's previous and new state bits.",
         "Translates both to state names.",
         "Appends a JSON line with the node, both states and the current comment when they differ."],
    config=[("LOG_FILE", "/var/spool/pbs/site/node_states.jsonl", "File to append to, on the server host."),
            ("IGNORE_BUSY_TRANSITIONS", True, "Skip changes that only involve job-busy, job-exclusive and resv-exclusive bits.")],
    imports="import json;import time",
    body=JSONL + '''
def main(e):
    new, old = e.vnode, e.vnode_o
    before, after = int(old.state or 0), int(new.state or 0)
    if IGNORE_BUSY_TRANSITIONS:
        busy = (pbs.ND_STATE_JOBBUSY | pbs.ND_STATE_JOB_EXCLUSIVE |
                pbs.ND_STATE_RESV_EXCLUSIVE)
        before, after = before & ~busy, after & ~busy
    if before == after:
        e.accept()
    _append(LOG_FILE, {"ts": int(time.time()), "node": str(new.name),
                       "from": old.extract_state_strs(),
                       "to": new.extract_state_strs(),
                       "comment": str(new.comment or "")})
    e.accept()
''',
    tests=[dict(name="went down", cfg={"LOG_FILE": "{tmp}/n.jsonl"}, vnode_o={"name": "node001", "state": 0}, vnode={"name": "node001", "state": 2, "comment": "node down: communication closed"}, expect="accept",
                check=["'ND_STATE_DOWN' in read(tmp + '/n.jsonl')", "'ND_STATE_FREE' in read(tmp + '/n.jsonl')"]),
           dict(name="busy transition ignored", cfg={"LOG_FILE": "{tmp}/n.jsonl"}, vnode_o={"name": "node001", "state": 0}, vnode={"name": "node001", "state": 16}, expect="accept", check=["read(tmp + '/n.jsonl') == ''"]),
           dict(name="unchanged", cfg={"LOG_FILE": "{tmp}/n.jsonl"}, vnode_o={"name": "node001", "state": 1}, vnode={"name": "node001", "state": 1}, expect="accept", check=["read(tmp + '/n.jsonl') == ''"])],
    caveats=["The modifyvnode event is part of current OpenPBS and is not available in older PBS Professional releases.",
             "On large clusters during an outage this file grows quickly; rotate it."],
    keywords=["pbs node state history", "pbs modifyvnode hook", "pbs node flapping log", "pbs when did node go down"],
    related=["audit-qmgr-changes", "report-long-down-nodes", "offline-node-on-failed-health-check"],
),
dict(
    slug="write-job-end-record",
    title="Write a JSON record when each PBS job ends",
    description="PBS jobobit hook that appends one JSON line per finished job with owner, queue, exit status, requested and used resources, ready for a log pipeline.",
    event="jobobit", category="audit-notify",
    summary="The accounting E record holds everything about a finished job but in a key=value format with its own quoting rules. This hook writes the same facts as JSON at the moment the job ends, so dashboards need no custom parser.",
    how=["Fires on the server when a job's obituary is processed.",
         "Collects identity, queue, exit status, run count, exec_host and both resource lists.",
         "Appends one JSON line to LOG_FILE."],
    config=[("LOG_FILE", "/var/spool/pbs/site/job_end.jsonl", "File to append to, on the server host.")],
    imports="import json;import time",
    body=JSONL + '''
def _res(holder):
    out = {}
    for k in holder.keys():
        out[k] = str(holder[k])
    return out


def main(e):
    job = e.job
    _append(LOG_FILE, {
        "ts": int(time.time()), "job": str(job.id),
        "owner": str(job.Job_Owner or "").split("@")[0],
        "queue": str(job.queue) if job.queue else "",
        "name": str(job.Job_Name or ""), "project": str(job.project or ""),
        "account": str(job.Account_Name or ""),
        "exit_status": job.Exit_status, "run_count": job.run_count,
        "exec_host": str(job.exec_host or ""),
        "requested": _res(job.Resource_List), "used": _res(job.resources_used)})
    e.accept()
''',
    tests=[dict(name="record", cfg={"LOG_FILE": "{tmp}/e.jsonl"}, job={"Job_Owner": "alice@login001", "queue": "workq", "Exit_status": 0, "Resource_List": {"ncpus": 4}, "resources_used": {"walltime": "00:10:00", "mem": "100mb"}}, expect="accept",
                check=["'\"owner\": \"alice\"' in read(tmp + '/e.jsonl')", "'\"walltime\": \"00:10:00\"' in read(tmp + '/e.jsonl')", "'\"exit_status\": 0' in read(tmp + '/e.jsonl')"]),
           dict(name="unwritable", cfg={"LOG_FILE": "{tmp}/no/e.jsonl"}, job={}, expect="accept", check=["'cannot write' in log"])],
    caveats=["The jobobit event is part of current OpenPBS and is not available in older PBS Professional releases; there, parse the accounting log instead."],
    keywords=["pbs job end json", "pbs jobobit hook", "pbs accounting to elasticsearch", "pbs finished job record"],
    related=["log-submissions-as-json", "update-allocation-ledger", "mail-admin-on-abnormal-job-exit"],
),
dict(
    slug="mail-admin-on-abnormal-job-exit",
    title="Mail admins when PBS jobs end with system-level errors",
    description="PBS jobobit hook that mails the admins when a job ends with a negative exit status, which PBS uses for its own failures, with a cap on mails per hour.",
    event="jobobit", category="audit-notify",
    summary="Negative exit statuses mean PBS itself could not start or finish the job: a failed prologue, a stage-in error, a MoM that went away. These point to node problems, and hearing about the first one beats finding a hundred failed jobs in the morning.",
    how=["Ignores jobs whose exit status is zero or positive.",
         "Counts mails already sent this hour in a small state file and stops at MAX_MAILS_PER_HOUR.",
         "Sends a short mail with job ID, owner, exit status and exec_host through sendmail."],
    config=[("MAIL_TO", "hpc-admins@example.org", "Recipient."),
            ("SENDMAIL", "/usr/sbin/sendmail", "Path to the sendmail binary on the server host."),
            ("MAX_MAILS_PER_HOUR", 10, "Upper bound on mails in any clock hour."),
            ("STATE_FILE", "/var/spool/pbs/site/abnormal_exit_mail.state", "Where the hourly counter is kept.")],
    imports="import subprocess;import time",
    body=MAILER + '''
def _allowed():
    hour = int(time.time() // 3600)
    count = 0
    try:
        with open(STATE_FILE) as fh:
            saved_hour, saved_count = fh.read().split()
            if int(saved_hour) == hour:
                count = int(saved_count)
    except (IOError, OSError, ValueError):
        pass
    if count >= MAX_MAILS_PER_HOUR:
        return False
    try:
        with open(STATE_FILE, "w") as fh:
            fh.write("%d %d\\n" % (hour, count + 1))
    except (IOError, OSError):
        pass
    return True


def main(e):
    job = e.job
    if job.Exit_status is None or int(job.Exit_status) >= 0:
        e.accept()
    if _allowed():
        _mail("PBS job %s ended with status %s" % (job.id, job.Exit_status),
              "job: %s\\nowner: %s\\nqueue: %s\\nexit status: %s\\nexec_host: %s\\n"
              % (job.id, job.Job_Owner, job.queue, job.Exit_status, job.exec_host))
    e.accept()
''',
    tests=[dict(name="normal exit no mail", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STATE_FILE": "{tmp}/st"}, stubs={"sendmail": "cat > {tmp}/mail"}, job={"Exit_status": 1}, expect="accept", check=["not os.path.exists(tmp + '/mail')"]),
           dict(name="negative exit mails", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STATE_FILE": "{tmp}/st"}, stubs={"sendmail": "cat > {tmp}/mail"}, now=1800000000, job={"Exit_status": -3, "Job_Owner": "alice@login001", "exec_host": "node001/0"}, expect="accept",
                check=["'Subject: PBS job 123.pbs-server ended with status -3' in read(tmp + '/mail')", "read(tmp + '/st').split()[1] == '1'"]),
           dict(name="rate limited", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STATE_FILE": "{tmp}/st"}, stubs={"sendmail": "cat > {tmp}/mail"}, now=1800000000, files={"{tmp}/st": "500000 10\n"}, job={"Exit_status": -3}, expect="accept", check=["not os.path.exists(tmp + '/mail')"])],
    caveats=["The server waits for sendmail to return, up to 20 seconds. Point SENDMAIL at a local queueing MTA, not a remote relay.",
             "Needs the jobobit event (current OpenPBS)."],
    keywords=["pbs job exit status negative", "pbs notify admin job failure", "pbs jobobit mail", "pbs prologue failed alert"],
    related=["write-job-end-record", "report-long-down-nodes", "rerun-job-on-node-failure"],
),
dict(
    slug="log-queue-wait-at-run",
    title="Log how long each PBS job waited before it ran",
    description="PBS runjob hook that computes each job's queue wait from its queue time when the scheduler starts it and writes the figure as a JSON line per start.",
    event="runjob", category="audit-notify", order=900,
    summary="Wait time is the number users care about most and the one the scheduler does not report directly. This hook records it at the moment of each start, by queue and job size, so you can chart it.",
    how=["Reads the job's qtime and the current time.",
         "Appends a JSON line with job ID, owner, queue, cores, walltime and wait in seconds.",
         "Always accepts the run request."],
    config=[("LOG_FILE", "/var/spool/pbs/site/queue_wait.jsonl", "File to append to, on the server host.")],
    imports="import json;import time",
    body=RL + JSONL + '''
def main(e):
    job = e.job
    now = int(time.time())
    qtime = int(job.qtime) if job.qtime else now
    wt = _rl(job, "walltime")
    _append(LOG_FILE, {
        "ts": now, "job": str(job.id),
        "owner": str(job.Job_Owner or "").split("@")[0],
        "queue": str(job.queue) if job.queue else "",
        "ncpus": int(_rl(job, "ncpus") or 0),
        "walltime_s": int(wt) if wt is not None else None,
        "wait_s": max(now - qtime, 0), "run_count": int(job.run_count or 0)})
    e.accept()
''',
    tests=[dict(name="wait recorded", cfg={"LOG_FILE": "{tmp}/w.jsonl"}, now=1800003600, job={"qtime": 1800000000, "queue": "workq", "Job_Owner": "alice@login001", "Resource_List": {"ncpus": 8, "walltime": "01:00:00"}}, expect="accept",
                check=["'\"wait_s\": 3600' in read(tmp + '/w.jsonl')", "'\"ncpus\": 8' in read(tmp + '/w.jsonl')"]),
           dict(name="unwritable", cfg={"LOG_FILE": "{tmp}/no/w.jsonl"}, job={}, expect="accept", check=["'cannot write' in log"])],
    caveats=["A runjob hook runs for every start attempt, including ones that fail later; a requeued job appears more than once, with run_count telling the attempts apart.",
             "A server with any runjob hook sends every run request through the hook machinery, which adds a little latency per job start."],
    keywords=["pbs queue wait time", "pbs job wait statistics", "pbs runjob hook logging", "pbs time in queue report"],
    related=["write-job-end-record", "log-submissions-as-json", "report-stuck-queued-jobs"],
),
dict(
    slug="report-stuck-queued-jobs",
    title="Report PBS jobs that have been queued for too long",
    description="PBS periodic server hook that finds jobs queued longer than a threshold and logs each with its scheduler comment, so stuck jobs are noticed.",
    event="periodic", category="audit-notify", freq=3600, alarm=120,
    summary="Jobs that can never run, because of an impossible request or a limit nobody will lift, sit in the queue for months. A regular listing with the scheduler's own comment makes them easy to find and fix or delete.",
    how=["Walks the server's jobs once per run.",
         "Selects jobs in state Q whose queue time is older than MAX_QUEUED_DAYS.",
         "Writes one log line per job and a tab-separated report file with owner, age and comment."],
    config=[("MAX_QUEUED_DAYS", 14, "Age at which a queued job is reported."),
            ("REPORT_FILE", "/var/spool/pbs/site/stuck_jobs.tsv", "Report rewritten on every run.")],
    imports="import time",
    body='''
def main(e):
    now = time.time()
    rows = []
    for job in pbs.server().jobs():
        if job.job_state != pbs.JOB_STATE_QUEUED or not job.qtime:
            continue
        age_days = (now - int(job.qtime)) / 86400.0
        if age_days >= MAX_QUEUED_DAYS:
            rows.append((age_days, str(job.id),
                         str(job.Job_Owner or "").split("@")[0],
                         str(job.queue) if job.queue else "",
                         str(job.comment or "")))
    rows.sort(reverse=True)
    try:
        with open(REPORT_FILE, "w") as fh:
            fh.write("days\\tjob\\towner\\tqueue\\tcomment\\n")
            for r in rows:
                fh.write("%.1f\\t%s\\t%s\\t%s\\t%s\\n" % r)
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot write report: %s" % (e.hook_name, exc))
    for r in rows:
        pbs.logmsg(pbs.LOG_DEBUG, "%s: job %s of %s queued %.1f days: %s"
                   % (e.hook_name, r[1], r[2], r[0], r[4]))
    e.accept()
''',
    tests=[dict(name="stuck job reported", cfg={"REPORT_FILE": "{tmp}/r.tsv"}, now=1800000000, server={"jobs": [
                {"id": "1.s", "Job_Owner": "alice@x", "job_state": "Q", "queue": "workq", "qtime": 1800000000 - 30 * 86400, "comment": "Not Running: Insufficient amount of resource: ncpus"},
                {"id": "2.s", "Job_Owner": "bob@x", "job_state": "Q", "queue": "workq", "qtime": 1800000000 - 3600},
                {"id": "3.s", "Job_Owner": "bob@x", "job_state": "R", "queue": "workq", "qtime": 1800000000 - 90 * 86400}]}, expect="accept",
                check=["'30.0\\t1.s\\talice' in read(tmp + '/r.tsv')", "'2.s' not in read(tmp + '/r.tsv')", "'3.s' not in read(tmp + '/r.tsv')", "'Insufficient' in log"]),
           dict(name="nothing stuck", cfg={"REPORT_FILE": "{tmp}/r.tsv"}, now=1800000000, expect="accept", check=["read(tmp + '/r.tsv').count('\\n') == 1", "log == ''"])],
    caveats=["Held and waiting jobs are not included; they are not running by the owner's choice.",
             "Confirm that your version lets a periodic server hook iterate pbs.server().jobs(); the event is documented for server housekeeping."],
    keywords=["pbs jobs stuck in queue", "pbs job never runs", "pbs periodic hook", "pbs old queued jobs report"],
    related=["report-long-down-nodes", "log-queue-wait-at-run", "reject-oversized-chunks"],
),
dict(
    slug="report-long-down-nodes",
    title="Send a daily digest of PBS nodes that stay down",
    description="PBS periodic server hook that mails a once-a-day list of vnodes that have been down or offline for more than a set number of hours, with comments.",
    event="periodic", category="audit-notify", freq=3600, alarm=120,
    summary="Nodes go offline for a quick fix and are forgotten, and capacity quietly shrinks. A daily list of long-unavailable nodes, with the comment that explains each, keeps them from being lost.",
    how=["Walks the server's vnodes and picks those with the down or offline bit set.",
         "Keeps those whose last state change is older than MIN_HOURS.",
         "Mails the list at most once per calendar day, tracked in a state file."],
    config=[("MIN_HOURS", 24, "How long a node must have been unavailable to be listed."),
            ("MAIL_TO", "hpc-admins@example.org", "Recipient."),
            ("SENDMAIL", "/usr/sbin/sendmail", "Path to the sendmail binary on the server host."),
            ("STATE_FILE", "/var/spool/pbs/site/down_nodes_digest.state", "Remembers the day the last digest was sent.")],
    imports="import subprocess;import time",
    body=MAILER + '''
def main(e):
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    try:
        with open(STATE_FILE) as fh:
            if fh.read().strip() == today:
                e.accept()
    except (IOError, OSError):
        pass
    bad = pbs.ND_STATE_DOWN | pbs.ND_STATE_OFFLINE
    lines = []
    for vn in pbs.server().vnodes():
        if not int(vn.state or 0) & bad:
            continue
        changed = int(vn.last_state_change_time or 0)
        hours = (now - changed) / 3600.0 if changed else None
        if hours is None or hours >= MIN_HOURS:
            lines.append("%-16s %-28s %8s h  %s" % (
                vn.name, ",".join(s.replace("ND_STATE_", "").lower()
                                  for s in vn.extract_state_strs()),
                "?" if hours is None else "%.0f" % hours, vn.comment or ""))
    if lines:
        _mail("PBS: %d node(s) unavailable for over %d hours" % (len(lines), MIN_HOURS),
              "\\n".join(sorted(lines)))
    try:
        with open(STATE_FILE, "w") as fh:
            fh.write(today + "\\n")
    except (IOError, OSError):
        pass
    e.accept()
''',
    tests=[dict(name="digest sent", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STATE_FILE": "{tmp}/st"}, stubs={"sendmail": "cat > {tmp}/mail"}, now=1800000000, server={"vnodes": [
                {"name": "node001", "state": 0}, {"name": "node002", "state": 1, "comment": "bad fan", "last_state_change_time": 1800000000 - 72 * 3600},
                {"name": "node003", "state": 2, "last_state_change_time": 1800000000 - 600}]}, expect="accept",
                check=["'node002' in read(tmp + '/mail')", "'bad fan' in read(tmp + '/mail')", "'node003' not in read(tmp + '/mail')", "'1 node(s)' in read(tmp + '/mail')"]),
           dict(name="already sent today", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STATE_FILE": "{tmp}/st"}, stubs={"sendmail": "cat > {tmp}/mail"}, now=1800000000, files={"{tmp}/st": "2027-01-15\n"}, server={"vnodes": [{"name": "node002", "state": 1, "last_state_change_time": 1}]}, expect="accept", check=["not os.path.exists(tmp + '/mail')"]),
           dict(name="all healthy", cfg={"SENDMAIL": "{tmp}/bin/sendmail", "STATE_FILE": "{tmp}/st"}, stubs={"sendmail": "cat > {tmp}/mail"}, now=1800000000, server={"vnodes": [{"name": "node001", "state": 0}]}, expect="accept", check=["not os.path.exists(tmp + '/mail')", "read(tmp + '/st').strip() == '2027-01-15'"])],
    caveats=["last_state_change_time is present in recent PBS versions; where it is missing every down node is listed with an unknown age."],
    keywords=["pbs down nodes report", "pbs offline nodes email", "pbs periodic hook vnodes", "pbs forgotten offline nodes"],
    related=["log-node-state-changes", "report-stuck-queued-jobs", "summarize-offline-nodes"],
),
# --------------------------------------------------------------- energy
dict(
    slug="set-cpu-governor-for-jobs",
    title="Switch the CPU governor when PBS jobs start and end",
    description="PBS execjob_begin and execjob_end hook that sets the cpufreq governor to performance while a whole-node job runs and back to a power-saving one after.",
    event="execjob_begin,execjob_end", category="energy-power",
    summary="Idle nodes waste power under the performance governor, and busy nodes lose speed under a power-saving one. Tying the governor to job start and end gives full speed for jobs and lower draw in between.",
    how=["Acts only for queues in WHOLE_NODE_QUEUES, where one job owns the node.",
         "At job begin writes BUSY_GOVERNOR to every CPU's scaling_governor file.",
         "At job end writes IDLE_GOVERNOR back."],
    config=[("WHOLE_NODE_QUEUES", ["wholenode", "mpi"], "Queues whose jobs have the node to themselves."),
            ("BUSY_GOVERNOR", "performance", "Governor while a job runs."),
            ("IDLE_GOVERNOR", "powersave", "Governor when the node is idle."),
            ("GOVERNOR_GLOB", "/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor", "sysfs files to write.")],
    imports="import glob",
    body='''
def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in WHOLE_NODE_QUEUES:
        e.accept()
    governor = BUSY_GOVERNOR if e.type == pbs.EXECJOB_BEGIN else IDLE_GOVERNOR
    failed = 0
    for path in glob.glob(GOVERNOR_GLOB):
        try:
            with open(path, "w") as fh:
                fh.write(governor)
        except (IOError, OSError):
            failed += 1
    if failed:
        pbs.logmsg(pbs.LOG_WARNING, "%s: could not set governor on %d CPUs"
                   % (e.hook_name, failed))
    e.accept()
''',
    tests=[dict(name="begin", cfg={"GOVERNOR_GLOB": "{tmp}/cpu[0-9]*/scaling_governor"}, files={"{tmp}/cpu0/scaling_governor": "powersave", "{tmp}/cpu1/scaling_governor": "powersave"}, job={"queue": "mpi"}, expect="accept", check=["read(tmp + '/cpu0/scaling_governor') == 'performance'", "read(tmp + '/cpu1/scaling_governor') == 'performance'"]),
           dict(name="end", event="execjob_end", cfg={"GOVERNOR_GLOB": "{tmp}/cpu[0-9]*/scaling_governor"}, files={"{tmp}/cpu0/scaling_governor": "performance"}, job={"queue": "mpi"}, expect="accept", check=["read(tmp + '/cpu0/scaling_governor') == 'powersave'"]),
           dict(name="shared queue untouched", cfg={"GOVERNOR_GLOB": "{tmp}/cpu[0-9]*/scaling_governor"}, files={"{tmp}/cpu0/scaling_governor": "powersave"}, job={"queue": "workq"}, expect="accept", check=["read(tmp + '/cpu0/scaling_governor') == 'powersave'"])],
    caveats=["Available governor names depend on the cpufreq driver: intel_pstate offers performance and powersave only.",
             "On shared nodes one job's end would slow its neighbours, so the hook is limited to whole-node queues."],
    keywords=["pbs cpu governor", "pbs power saving idle nodes", "pbs cpufreq hook", "pbs performance governor jobs"],
    related=["record-job-energy", "publish-node-power-draw", "drop-page-cache-after-job"],
),
dict(
    slug="record-job-energy",
    title="Record the CPU energy used by each PBS job",
    description="PBS execjob_begin and execjob_epilogue hook that reads RAPL energy counters at job start and end and logs the joules each node spent on the job.",
    event="execjob_begin,execjob_epilogue", category="energy-power",
    summary="Energy per job is the basis for any efficiency report or energy-aware charging, and on Intel and AMD nodes the CPU packages already count it. This hook takes the counter difference over the job's life on each node.",
    how=["At job begin, stores the sum of the RAPL package counters in a per-job state file.",
         "At the epilogue, reads the counters again and computes the difference, correcting for counter wrap.",
         "Logs the joules against the job and, on whole-node queues, sets resources_used.energy in kWh on the primary host."],
    config=[("RAPL_GLOB", "/sys/class/powercap/intel-rapl:[0-9]*/energy_uj", "Package energy counters (microjoules)."),
            ("RAPL_MAX_GLOB", "/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj", "Counter ranges, used to correct wrap-around."),
            ("STATE_DIR", "/var/spool/pbs/mom_priv/energy", "Where the start readings are kept."),
            ("SET_ENERGY_QUEUES", ["wholenode", "mpi"], "Queues where the node's energy is attributed to the job in resources_used.energy.")],
    imports="import glob;import os",
    body=RAPL + '''
def main(e):
    job = e.job
    jid = str(job.id)
    state = os.path.join(STATE_DIR, jid)
    now = _rapl_joules()
    if now is None:
        e.accept()  # no RAPL on this node
    if e.type == pbs.EXECJOB_BEGIN:
        if not os.path.isdir(STATE_DIR):
            os.makedirs(STATE_DIR, 0o700)
        with open(state, "w") as fh:
            fh.write("%r\\n" % now)
        e.accept()
    try:
        with open(state) as fh:
            start = float(fh.read().strip())
        os.unlink(state)
    except (IOError, OSError, ValueError):
        e.accept()
    joules = now - start
    if joules < 0:
        # one or more counters wrapped; add the total range once
        span = 0.0
        for path in glob.glob(RAPL_MAX_GLOB):
            try:
                with open(path) as fh:
                    span += int(fh.read().strip()) / 1e6
            except (IOError, OSError, ValueError):
                pass
        joules += span
    pbs.logjobmsg(jid, "%s: %.0f J CPU package energy on %s"
                  % (e.hook_name, joules, pbs.get_local_nodename()))
    queue = str(job.queue) if job.queue else ""
    if queue in SET_ENERGY_QUEUES and job.in_ms_mom():
        job.resources_used["energy"] = joules / 3.6e6
    e.accept()
''',
    tests=[dict(name="begin stores reading", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj", "STATE_DIR": "{tmp}/st"}, files={"{tmp}/rapl0/energy_uj": "1000000000\n", "{tmp}/rapl1/energy_uj": "2000000000\n"}, job={}, expect="accept", check=["float(read(tmp + '/st/123.pbs-server')) == 3000.0"]),
           dict(name="epilogue computes delta", event="execjob_epilogue", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj", "STATE_DIR": "{tmp}/st"}, files={"{tmp}/rapl0/energy_uj": "4600000000\n", "{tmp}/st/123.pbs-server": "1000.0\n"}, job={"queue": "mpi"}, expect="accept",
                check=["'3600 J' in joblog", "abs(job.resources_used['energy'] - 0.001) < 1e-9", "not os.path.exists(tmp + '/st/123.pbs-server')"]),
           dict(name="counter wrapped", event="execjob_epilogue", cfg={"RAPL_GLOB": "{tmp}/rapl*/energy_uj", "RAPL_MAX_GLOB": "{tmp}/rapl*/max_energy_range_uj", "STATE_DIR": "{tmp}/st"}, files={"{tmp}/rapl0/energy_uj": "100000000\n", "{tmp}/rapl0/max_energy_range_uj": "262143000000\n", "{tmp}/st/123.pbs-server": "262000.0\n"}, job={"queue": "workq"}, expect="accept",
                check=["'243 J' in joblog", "job.resources_used['energy'] is None"]),
           dict(name="no rapl", cfg={"RAPL_GLOB": "{tmp}/none*", "STATE_DIR": "{tmp}/st"}, job={}, expect="accept", check=["not os.path.exists(tmp + '/st')"])],
    caveats=["RAPL covers CPU packages (and DRAM on some servers), not GPUs, fans or power supply losses; treat it as a lower bound.",
             "Only the primary host sets resources_used.energy here, so for multi-node jobs add up the per-node log lines instead. Confirm how your version merges energy values from sister nodes before charging on it.",
             "A counter that wraps more than once during a very long job is undercounted."],
    keywords=["pbs job energy consumption", "pbs rapl hook", "pbs resources_used.energy", "pbs energy accounting per job"],
    related=["publish-node-power-draw", "set-cpu-governor-for-jobs", "append-usage-summary-to-job-output"],
),
dict(
    slug="publish-node-power-draw",
    title="Publish each PBS node's power draw as a resource",
    description="PBS exechost_periodic hook that derives average CPU package power from RAPL counters between runs and publishes it as node_power_w on the vnode.",
    event="exechost_periodic", category="energy-power", freq=120,
    summary="To manage a power budget you first need to see power next to the scheduler's view of each node. This hook turns the RAPL energy counters into watts and publishes the figure where pbsnodes and other hooks can read it.",
    how=["Reads the RAPL package counters and the time.",
         "Compares them with the previous reading kept in a state file to get average watts over the interval.",
         "Sets resources_available.node_power_w on the local vnode and saves the new reading."],
    config=[("RAPL_GLOB", "/sys/class/powercap/intel-rapl:[0-9]*/energy_uj", "Package energy counters (microjoules)."),
            ("STATE_FILE", "/var/spool/pbs/mom_priv/power_sample", "Previous reading."),
            ("MAX_PLAUSIBLE_W", 5000, "Readings above this (for example after a counter wrap) are discarded.")],
    custom=["node_power_w"], imports="import glob;import time",
    body=RAPL + '''
def main(e):
    me = pbs.get_local_nodename()
    joules = _rapl_joules()
    if joules is None or me not in e.vnode_list:
        e.accept()
    now = time.time()
    prev = None
    try:
        with open(STATE_FILE) as fh:
            prev = [float(x) for x in fh.read().split()]
    except (IOError, OSError, ValueError):
        pass
    with open(STATE_FILE, "w") as fh:
        fh.write("%r %r\\n" % (now, joules))
    if prev and len(prev) == 2 and now > prev[0]:
        watts = (joules - prev[1]) / (now - prev[0])
        if 0 <= watts <= MAX_PLAUSIBLE_W:
            e.vnode_list[me].resources_available["node_power_w"] = int(round(watts))
    e.accept()
''',
    tests=[dict(name="first sample", cfg={"RAPL_GLOB": "{tmp}/r*/energy_uj", "STATE_FILE": "{tmp}/st"}, now=1000, files={"{tmp}/r0/energy_uj": "5000000000\n"}, expect="accept", check=["sets == []", "read(tmp + '/st').split()[1] == '5000.0'"]),
           dict(name="watts published", cfg={"RAPL_GLOB": "{tmp}/r*/energy_uj", "STATE_FILE": "{tmp}/st"}, now=1100, files={"{tmp}/r0/energy_uj": "35000000000\n", "{tmp}/st": "1000.0 5000.0\n"}, expect="accept", check=["vnl['node001'].resources_available['node_power_w'] == 300"]),
           dict(name="wrap discarded", cfg={"RAPL_GLOB": "{tmp}/r*/energy_uj", "STATE_FILE": "{tmp}/st"}, now=1100, files={"{tmp}/r0/energy_uj": "1000000\n", "{tmp}/st": "1000.0 5000.0\n"}, expect="accept", check=["sets == []"]),
           dict(name="no rapl", cfg={"RAPL_GLOB": "{tmp}/none*", "STATE_FILE": "{tmp}/st"}, expect="accept", check=["not os.path.exists(tmp + '/st')"])],
    caveats=["This is CPU package power. For whole-node power read the BMC (for example with ipmitool dcmi power reading) and publish that instead.",
             "Every update of a vnode resource is sent to the server; keep the hook frequency modest on large clusters."],
    keywords=["pbs node power draw", "pbs rapl watts resource", "pbs power monitoring hook", "pbs energy aware scheduling"],
    related=["record-job-energy", "guard-cluster-power-cap", "set-cpu-governor-for-jobs"],
),
dict(
    slug="guard-cluster-power-cap",
    title="Delay large PBS jobs while the cluster is near its power cap",
    description="PBS runjob hook that adds up node_power_w over all vnodes and refuses to start jobs above a core count while the total is over a configured cap.",
    event="runjob", category="energy-power",
    summary="Sites with a contracted power limit or limited cooling need the scheduler to stop adding load when draw is high. This hook uses the per-node power figures to hold back big job starts until draw falls.",
    how=["Sums resources_available.node_power_w over the server's vnodes.",
         "Accepts every job when the total is under POWER_CAP_KW, and small jobs always.",
         "Rejects the start of jobs above BIG_JOB_CORES while over the cap, so they stay queued."],
    config=[("POWER_CAP_KW", 400.0, "Total CPU package power at which large starts are held back."),
            ("BIG_JOB_CORES", 256, "Jobs with more cores than this are delayed while over the cap."),
            ("EXEMPT_QUEUES", ["priority"], "Queues never delayed.")],
    custom=["node_power_w"],
    body=RL + '''
def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES or int(_rl(job, "ncpus") or 0) <= BIG_JOB_CORES:
        e.accept()
    total_w = 0
    for vn in pbs.server().vnodes():
        try:
            total_w += int(vn.resources_available["node_power_w"] or 0)
        except Exception:
            pass
    if total_w / 1000.0 > POWER_CAP_KW:
        e.reject("cluster draw %.0f kW is over the %.0f kW cap; large job starts "
                 "are delayed" % (total_w / 1000.0, POWER_CAP_KW))
    e.accept()
''',
    tests=[dict(name="under cap", job={"Resource_List": {"ncpus": 1024}}, server={"vnodes": [{"name": "n1", "resources_available": {"node_power_w": 300}}]}, expect="accept"),
           dict(name="over cap big job", cfg={"POWER_CAP_KW": 0.5}, job={"Resource_List": {"ncpus": 1024}}, server={"vnodes": [{"name": "n1", "resources_available": {"node_power_w": 300}}, {"name": "n2", "resources_available": {"node_power_w": 400}}]}, expect="reject", match="over the"),
           dict(name="over cap small job", cfg={"POWER_CAP_KW": 0.5}, job={"Resource_List": {"ncpus": 8}}, server={"vnodes": [{"name": "n1", "resources_available": {"node_power_w": 900}}]}, expect="accept")],
    caveats=["The scheduler retries a rejected job on later cycles; while over the cap each retry walks every vnode. Raise BIG_JOB_CORES or lengthen the scheduler cycle if this shows up in cycle time.",
             "The figure is only as current as the publishing hook's interval, and it reacts after the fact: it cannot predict what a new job will draw."],
    keywords=["pbs power cap", "pbs limit cluster power", "pbs runjob hook reject", "pbs energy aware job start"],
    related=["publish-node-power-draw", "defer-large-jobs-to-off-hours", "record-job-energy"],
),
# ------------------------------------------------------------ containers
dict(
    slug="validate-container-image",
    title="Restrict PBS container jobs to approved registries",
    description="PBS queuejob hook that checks the container image a job names in its environment against approved registries and blocks privileged runtime options.",
    event="queuejob", category="containers",
    summary="Container jobs that pull arbitrary images from the internet, or pass options such as --privileged, bypass the controls on the rest of the software stack. This hook accepts only images from registries and paths you list.",
    how=["Reads the image reference from the job variable named in IMAGE_VAR.",
         "Accepts local image files under ALLOWED_PATH_PREFIXES and registry references that start with an entry in ALLOWED_REGISTRIES.",
         "Rejects other images, and any blocked option found in the variable named in OPTIONS_VAR."],
    config=[("IMAGE_VAR", "CONTAINER_IMAGE", "Job environment variable that names the image (qsub -v CONTAINER_IMAGE=...)."),
            ("OPTIONS_VAR", "CONTAINER_OPTS", "Job environment variable with extra runtime options."),
            ("ALLOWED_REGISTRIES", ["registry.example.org/", "docker://registry.example.org/"], "Accepted registry prefixes."),
            ("ALLOWED_PATH_PREFIXES", ["/apps/containers/", "/project/"], "Accepted directories for image files."),
            ("BLOCKED_OPTIONS", ["--privileged", "--cap-add", "--device", "--pid=host", "--net=host", "--fakeroot"], "Runtime options users may not pass.")],
    body='''
def main(e):
    env = e.job.Variable_List
    if not env or IMAGE_VAR not in env or not str(env[IMAGE_VAR]):
        e.accept()  # not a container job
    image = str(env[IMAGE_VAR])
    if image.startswith("/"):
        ok = ".." not in image.split("/") and \\
            any(image.startswith(p) for p in ALLOWED_PATH_PREFIXES)
    else:
        ok = any(image.startswith(r) for r in ALLOWED_REGISTRIES)
    if not ok:
        e.reject("Container image '%s' is not from an approved location. "
                 "Allowed: %s" % (image, ", ".join(ALLOWED_REGISTRIES +
                                                    ALLOWED_PATH_PREFIXES)))
    opts = str(env[OPTIONS_VAR]) if OPTIONS_VAR in env else ""
    for word in opts.split():
        for blocked in BLOCKED_OPTIONS:
            if word == blocked or word.startswith(blocked + "=") or \\
                    word.startswith(blocked):
                e.reject("Container option '%s' is not allowed." % word)
    e.accept()
''',
    tests=[dict(name="not a container job", job={}, expect="accept"),
           dict(name="approved registry", job={"Variable_List": {"CONTAINER_IMAGE": "registry.example.org/ml/pytorch:2.3"}}, expect="accept"),
           dict(name="public image", job={"Variable_List": {"CONTAINER_IMAGE": "docker://docker.io/library/ubuntu"}}, expect="reject", match="approved"),
           dict(name="path traversal", job={"Variable_List": {"CONTAINER_IMAGE": "/project/../etc/x.sif"}}, expect="reject"),
           dict(name="privileged", job={"Variable_List": {"CONTAINER_IMAGE": "/apps/containers/a.sif", "CONTAINER_OPTS": "--nv --privileged"}}, expect="reject", match="--privileged")],
    caveats=["The variable names are a site convention shared with whatever launches the container (a wrapper script or the PBS container hook). A user who runs the container runtime directly in the job script is not covered.",
             "PBS stores commas in variable values escaped; image references with commas may not compare as written."],
    keywords=["pbs container image policy", "pbs apptainer registry allowlist", "pbs singularity jobs restrict", "pbs block privileged containers"],
    related=["check-container-image-on-node", "remove-leftover-containers", "reject-dangerous-env-vars"],
),
dict(
    slug="check-container-image-on-node",
    title="Check the container image exists before a PBS job starts",
    description="PBS execjob_begin hook that verifies the image file a container job names is readable on the execution host and deletes the job with a clear reason if not.",
    event="execjob_begin", category="containers",
    summary="A container job whose image path has a typo, or sits on a filesystem the compute nodes do not mount, waits in the queue and then fails in its first second with an obscure runtime error. This hook checks the file first and explains.",
    how=["Reads the image path from the job variable named in IMAGE_VAR; registry references are skipped.",
         "Checks on the primary execution host that the path is a readable regular file of at least MIN_BYTES.",
         "If not, logs the reason against the job, deletes the job and rejects the start."],
    config=[("IMAGE_VAR", "CONTAINER_IMAGE", "Job environment variable that names the image."),
            ("MIN_BYTES", 1024, "Smaller files are treated as truncated images.")],
    imports="import os",
    body='''
def main(e):
    job = e.job
    env = job.Variable_List
    if not job.in_ms_mom() or not env or IMAGE_VAR not in env:
        e.accept()
    image = str(env[IMAGE_VAR])
    if not image.startswith("/"):
        e.accept()  # pulled from a registry at run time
    reason = None
    if not os.path.isfile(image):
        reason = "does not exist on %s" % pbs.get_local_nodename()
    elif not os.access(image, os.R_OK):
        reason = "is not readable"
    elif os.path.getsize(image) < MIN_BYTES:
        reason = "is only %d bytes" % os.path.getsize(image)
    if reason is None:
        e.accept()
    pbs.logjobmsg(str(job.id), "%s: container image %s %s; deleting job"
                  % (e.hook_name, image, reason))
    job.delete()
    e.reject("container image %s %s" % (image, reason))
''',
    tests=[dict(name="image ok", files={"{tmp}/a.sif": "x" * 4096}, job={"Variable_List": {"CONTAINER_IMAGE": "{tmp}/a.sif"}}, expect="accept"),
           dict(name="missing", job={"Variable_List": {"CONTAINER_IMAGE": "{tmp}/nope.sif"}}, expect="reject", match="does not exist", check=["job._delete", "'deleting job' in joblog"]),
           dict(name="truncated", files={"{tmp}/a.sif": "x"}, job={"Variable_List": {"CONTAINER_IMAGE": "{tmp}/a.sif"}}, expect="reject", match="only 1 bytes"),
           dict(name="registry ref skipped", job={"Variable_List": {"CONTAINER_IMAGE": "docker://registry.example.org/x"}}, expect="accept")],
    caveats=["The check runs as root, so a file the user cannot read still passes; the runtime then reports the permission error.",
             "Deleting the job is deliberate: requeueing would repeat the failure. The user sees the reason in the job's server log entry (tracejob), not in the output file."],
    keywords=["pbs container job image not found", "pbs apptainer sif missing", "pbs execjob_begin delete job", "pbs singularity job fails immediately"],
    related=["validate-container-image", "remove-leftover-containers", "check-filesystems-before-job"],
),
dict(
    slug="remove-leftover-containers",
    title="Remove containers a PBS job left running",
    description="PBS execjob_end hook that lists containers labeled with the ended job's ID through the container CLI and force-removes them from the node.",
    event="execjob_end", category="containers", alarm=120,
    summary="Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after PBS has cleaned up the job's own processes. This hook removes them by label.",
    how=["Runs the container CLI to list container IDs whose label matches the job ID.",
         "Force-removes each container found.",
         "Logs the count against the job; does nothing on nodes without the runtime."],
    config=[("RUNTIME", "/usr/bin/docker", "Container CLI: docker or podman."),
            ("LABEL", "pbs_jobid", "Label your launch wrapper puts on containers, with the job ID as value.")],
    imports="import subprocess",
    body=RUN + '''
def main(e):
    jid = str(e.job.id)
    rc, out = _run([RUNTIME, "ps", "-a", "-q", "--filter",
                    "label=%s=%s" % (LABEL, jid)], 30)
    if rc != 0:
        e.accept()
    ids = out.split()
    for cid in ids:
        _run([RUNTIME, "rm", "-f", cid], 30)
    if ids:
        pbs.logjobmsg(jid, "%s: removed %d leftover container(s)"
                      % (e.hook_name, len(ids)))
    e.accept()
''',
    tests=[dict(name="containers removed", cfg={"RUNTIME": "{tmp}/bin/docker"}, stubs={"docker": "echo \"$@\" >> {tmp}/calls; if [ \"$1\" = ps ]; then echo abc123; echo def456; fi"}, job={}, expect="accept",
                check=["'label=pbs_jobid=123.pbs-server' in read(tmp + '/calls')", "'rm -f abc123' in read(tmp + '/calls')", "'rm -f def456' in read(tmp + '/calls')", "'removed 2' in joblog"]),
           dict(name="none left", cfg={"RUNTIME": "{tmp}/bin/docker"}, stubs={"docker": "exit 0"}, job={}, expect="accept", check=["joblog == ''"]),
           dict(name="no runtime", cfg={"RUNTIME": "{tmp}/bin/missing"}, job={}, expect="accept", check=["joblog == ''"])],
    caveats=["It only finds containers that carry the label, so the wrapper that starts containers must add --label pbs_jobid=$PBS_JOBID.",
             "Apptainer and Singularity containers are ordinary child processes and need no such cleanup."],
    keywords=["pbs docker container cleanup", "pbs podman leftover containers", "pbs epilogue remove containers", "pbs container still running after job"],
    related=["validate-container-image", "check-container-image-on-node", "kill-stray-user-processes"],
),
# -------------------------------------------------------- admin utilities
dict(
    slug="summarize-offline-nodes",
    title="Summarize offline and down PBS nodes with reasons",
    description="PBS admin utility in Python that reads pbsnodes JSON output and prints unavailable nodes grouped by comment, with how long each has been in that state.",
    kind="admin utility", category="admin-utilities",
    summary="pbsnodes -l lists unavailable nodes one per line with no sense of which share a cause. This tool groups them by comment so that forty nodes offlined for the same firmware issue read as one line.",
    how=["Runs pbsnodes -a -F json, or reads the same JSON from a file given as argument.",
         "Keeps nodes whose state includes offline, down, stale or unknown.",
         "Prints one block per distinct comment with the node count, the longest time in state and the node names."],
    config=[("PBSNODES", "/opt/pbs/bin/pbsnodes", "Path to pbsnodes."),
            ("BAD_STATES", ["offline", "down", "stale", "state-unknown"], "State words that count as unavailable.")],
    imports="import json;import subprocess;import sys;import time",
    body='''
def load(argv):
    if len(argv) > 1:
        with open(argv[1]) as fh:
            return json.load(fh)
    out = subprocess.run([PBSNODES, "-a", "-F", "json"], stdout=subprocess.PIPE,
                         universal_newlines=True, timeout=120).stdout
    return json.loads(out)


def main(argv):
    try:
        data = load(argv)
    except Exception as exc:
        sys.stderr.write("cannot read node data: %s\\n" % exc)
        return 1
    now = time.time()
    groups = {}
    for name, node in sorted(data.get("nodes", {}).items()):
        states = [s.strip() for s in str(node.get("state", "")).split(",")]
        if not any(s in BAD_STATES for s in states):
            continue
        key = (",".join(states), node.get("comment", "(no comment)"))
        changed = node.get("last_state_change_time")
        hours = (now - float(changed)) / 3600.0 if changed else 0.0
        groups.setdefault(key, []).append((name, hours))
    if not groups:
        print("all nodes available")
        return 0
    for (state, comment), members in sorted(groups.items(),
                                            key=lambda kv: -len(kv[1])):
        print("%d node(s)  state=%s  longest=%.0fh" % (
            len(members), state, max(h for _, h in members)))
        print("  reason: %s" % comment)
        print("  nodes : %s" % " ".join(n for n, _ in members))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
''',
    install='''cp summarize-offline-nodes.py /usr/local/sbin/pbs-offline-summary
chmod 755 /usr/local/sbin/pbs-offline-summary
pbs-offline-summary                 # live data from pbsnodes
pbs-offline-summary nodes.json      # or a saved "pbsnodes -a -F json" dump''',
    tests=[dict(name="grouped", files={"{tmp}/n.json": '{"nodes": {"node001": {"state": "free"}, "node002": {"state": "offline", "comment": "bad fan"}, "node003": {"state": "down,offline", "comment": "bad fan"}, "node004": {"state": "offline", "comment": "bad fan"}}}'}, args=["{tmp}/n.json"],
                stdout=r"2 node\(s\)  state=offline.*reason: bad fan.*nodes : node002 node004.*1 node\(s\)  state=down,offline"),
           dict(name="all fine", files={"{tmp}/n.json": '{"nodes": {"node001": {"state": "job-busy"}}}'}, args=["{tmp}/n.json"], stdout="all nodes available"),
           dict(name="live via pbsnodes", cfg={"PBSNODES": "{tmp}/bin/pbsnodes"}, stubs={"pbsnodes": "echo '{\"nodes\": {\"n1\": {\"state\": \"down\"}}}'"}, stdout=r"1 node\(s\)  state=down.*no comment"),
           dict(name="bad input", files={"{tmp}/n.json": "not json"}, args=["{tmp}/n.json"], expect_exit=1, stderr="cannot read")],
    caveats=["JSON output from pbsnodes needs PBS Professional 14 or later, or OpenPBS."],
    keywords=["pbsnodes offline summary", "pbs list down nodes with comments", "pbsnodes json parse", "pbs node status report script"],
    related=["pending-reasons-summary", "core-hours-by-account", "license-count-for-server-dyn-res"],
),
dict(
    slug="pending-reasons-summary",
    title="Summarize why PBS jobs are waiting",
    description="PBS admin utility in Python that reads qstat JSON output and counts queued jobs by scheduler comment, showing the main reasons work is not starting.",
    kind="admin utility", category="admin-utilities",
    summary="With thousands of queued jobs, reading comments one job at a time does not show the pattern. This tool collapses the scheduler's comments into a ranked list of reasons with job and core counts.",
    how=["Runs qstat -f -F json, or reads the same JSON from a file given as argument.",
         "Takes jobs in state Q and normalizes their comment by replacing numbers with N.",
         "Prints each distinct reason with the number of jobs, the cores requested and an example job ID."],
    config=[("QSTAT", "/opt/pbs/bin/qstat", "Path to qstat."),
            ("TOP", 15, "Number of reasons to print.")],
    imports="import json;import re;import subprocess;import sys",
    body='''
def load(argv):
    if len(argv) > 1:
        with open(argv[1]) as fh:
            return json.load(fh)
    out = subprocess.run([QSTAT, "-f", "-F", "json"], stdout=subprocess.PIPE,
                         universal_newlines=True, timeout=300).stdout
    return json.loads(out)


def main(argv):
    try:
        data = load(argv)
    except Exception as exc:
        sys.stderr.write("cannot read job data: %s\\n" % exc)
        return 1
    reasons = {}
    for jid, job in data.get("Jobs", {}).items():
        if job.get("job_state") != "Q":
            continue
        comment = re.sub(r"\\d+", "N", str(job.get("comment", "(no comment yet)")))
        ncpus = int(job.get("Resource_List", {}).get("ncpus", 0) or 0)
        entry = reasons.setdefault(comment, [0, 0, jid])
        entry[0] += 1
        entry[1] += ncpus
    if not reasons:
        print("no queued jobs")
        return 0
    print("%6s %8s  %-18s %s" % ("jobs", "cores", "example", "reason"))
    ranked = sorted(reasons.items(), key=lambda kv: -kv[1][0])[:TOP]
    for comment, (count, cores, example) in ranked:
        print("%6d %8d  %-18s %s" % (count, cores, example, comment))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
''',
    install='''cp pending-reasons-summary.py /usr/local/sbin/pbs-pending-reasons
chmod 755 /usr/local/sbin/pbs-pending-reasons
pbs-pending-reasons                 # live data from qstat
pbs-pending-reasons jobs.json       # or a saved "qstat -f -F json" dump''',
    tests=[dict(name="ranked", files={"{tmp}/j.json": '{"Jobs": {"1.s": {"job_state": "Q", "comment": "Not Running: Insufficient amount of resource: ncpus (R: 64 A: 12 T: 128)", "Resource_List": {"ncpus": 64}}, "2.s": {"job_state": "Q", "comment": "Not Running: Insufficient amount of resource: ncpus (R: 32 A: 12 T: 128)", "Resource_List": {"ncpus": 32}}, "3.s": {"job_state": "R", "comment": "Job run at x"}, "4.s": {"job_state": "Q", "Resource_List": {"ncpus": 1}}}}'}, args=["{tmp}/j.json"],
                stdout=r"\s+2\s+96\s+\S+\s+Not Running: Insufficient amount of resource: ncpus \(R: N A: N T: N\)\n\s+1\s+1\s+4\.s\s+\(no comment yet\)"),
           dict(name="empty", files={"{tmp}/j.json": '{"Jobs": {}}'}, args=["{tmp}/j.json"], stdout="no queued jobs"),
           dict(name="bad file", args=["{tmp}/missing.json"], expect_exit=1, stderr="cannot read")],
    caveats=["The comment is the scheduler's last word on a job and may be a cycle old.",
             "On very large queues qstat -f -F json produces a lot of output; run it against a saved dump during busy periods."],
    keywords=["pbs why is my job not running", "pbs queued jobs reasons", "qstat json comment summary", "pbs pending reason report"],
    related=["summarize-offline-nodes", "core-hours-by-account", "walltime-accuracy-by-user"],
),
dict(
    slug="core-hours-by-account",
    title="Report PBS core-hours by account from accounting logs",
    description="PBS admin utility in Python that parses end-of-job records in the accounting logs and totals core-hours and job counts per account, project or user.",
    kind="admin utility", category="admin-utilities",
    summary="The accounting directory has one file per day of semicolon and key=value records. This tool reads the E records from the files you name and prints usage totals by the field you choose.",
    how=["Reads the accounting files given on the command line and keeps E (job end) records.",
         "Splits each record into key=value pairs, honoring quoted values.",
         "Adds ncpus times used walltime to the chosen group and prints a table sorted by core-hours."],
    config=[("GROUP_BY", "account", "Default grouping field: account, project, user, group or queue."),
            ("UNKNOWN", "(none)", "Label for records without the grouping field.")],
    imports="import re;import sys",
    body='''
PAIR = re.compile(r'(\\S+?)=("(?:[^"\\\\]|\\\\.)*"|\\S*)')


def seconds(hms):
    parts = [int(p) for p in hms.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def main(argv):
    args = argv[1:]
    group_by = GROUP_BY
    if len(args) >= 2 and args[0] == "--by":
        group_by, args = args[1], args[2:]
    if not args:
        sys.stderr.write("usage: %s [--by account|project|user|group|queue] "
                         "ACCOUNTING_FILE...\\n" % argv[0])
        return 2
    totals = {}
    for path in args:
        try:
            fh = open(path, errors="replace")
        except (IOError, OSError) as exc:
            sys.stderr.write("skipping %s: %s\\n" % (path, exc))
            continue
        with fh:
            for line in fh:
                fields = line.rstrip("\\n").split(";", 3)
                if len(fields) < 4 or fields[1] != "E":
                    continue
                rec = dict((k, v.strip('"')) for k, v in PAIR.findall(fields[3]))
                try:
                    ncpus = int(rec.get("Resource_List.ncpus", 1))
                    used = seconds(rec.get("resources_used.walltime", "0"))
                except ValueError:
                    continue
                key = rec.get(group_by) or UNKNOWN
                entry = totals.setdefault(key, [0, 0.0])
                entry[0] += 1
                entry[1] += ncpus * used / 3600.0
    print("%-24s %8s %14s" % (group_by, "jobs", "core-hours"))
    for key, (jobs, hours) in sorted(totals.items(), key=lambda kv: -kv[1][1]):
        print("%-24s %8d %14.1f" % (key, jobs, hours))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
''',
    install='''cp core-hours-by-account.py /usr/local/sbin/pbs-core-hours
chmod 755 /usr/local/sbin/pbs-core-hours
# accounting files live in $PBS_HOME/server_priv/accounting, one per day (YYYYMMDD)
pbs-core-hours /var/spool/pbs/server_priv/accounting/202701*
pbs-core-hours --by user /var/spool/pbs/server_priv/accounting/20270101''',
    tests=[dict(name="by account", files={"{tmp}/20270101": '01/01/2027 10:00:00;E;1.s;user=alice group=chem account="proj123" project=_pbs_project_default jobname=a queue=workq Resource_List.ncpus=8 resources_used.walltime=02:00:00 Exit_status=0\n01/01/2027 11:00:00;E;2.s;user=bob group=phys account="proj 456" queue=workq Resource_List.ncpus=4 resources_used.walltime=00:30:00 Exit_status=0\n01/01/2027 11:00:00;Q;3.s;queue=workq\n01/01/2027 12:00:00;E;4.s;user=alice account="proj123" queue=workq Resource_List.ncpus=2 resources_used.walltime=01:00:00\n'}, args=["{tmp}/20270101"],
                stdout=r"proj123\s+2\s+18\.0\nproj 456\s+1\s+2\.0"),
           dict(name="by user", files={"{tmp}/a": '01/01/2027 10:00:00;E;1.s;user=alice queue=workq Resource_List.ncpus=8 resources_used.walltime=02:00:00\n'}, args=["--by", "user", "{tmp}/a"], stdout=r"alice\s+1\s+16\.0"),
           dict(name="usage", args=[], expect_exit=2, stderr="usage"),
           dict(name="missing file skipped", args=["{tmp}/nope"], stderr="skipping", stdout="core-hours")],
    caveats=["Jobs that ran across a requeue produce R records as well as a final E record; only the last run's walltime is in the E record.",
             "Core-hours here are cores held times elapsed time, not CPU time used."],
    keywords=["pbs accounting log parse", "pbs core hours report", "pbs usage by account", "pbs accounting E record python"],
    related=["walltime-accuracy-by-user", "pending-reasons-summary", "summarize-offline-nodes"],
),
dict(
    slug="walltime-accuracy-by-user",
    title="Report how well PBS users estimate walltime",
    description="PBS admin utility in Python that compares requested and used walltime in accounting E records and ranks users by how much time they over-request.",
    kind="admin utility", category="admin-utilities",
    summary="Backfill works only as well as walltime requests are accurate, and a few users who always ask for the maximum can spoil it for everyone. This tool shows who they are, with the numbers to start a conversation.",
    how=["Reads E records from the accounting files given on the command line.",
         "For each job with both values, computes used walltime divided by requested walltime.",
         "Prints per user the job count, median accuracy and the requested-but-unused core-hours, sorted by the latter."],
    config=[("MIN_JOBS", 5, "Users with fewer finished jobs are not listed."),
            ("SUCCESS_ONLY", True, "Ignore jobs with a non-zero exit status, which often stop early.")],
    imports="import re;import sys",
    body='''
PAIR = re.compile(r'(\\S+?)=("(?:[^"\\\\]|\\\\.)*"|\\S*)')


def seconds(hms):
    parts = [int(p) for p in hms.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def main(argv):
    if len(argv) < 2:
        sys.stderr.write("usage: %s ACCOUNTING_FILE...\\n" % argv[0])
        return 2
    users = {}
    for path in argv[1:]:
        try:
            fh = open(path, errors="replace")
        except (IOError, OSError) as exc:
            sys.stderr.write("skipping %s: %s\\n" % (path, exc))
            continue
        with fh:
            for line in fh:
                fields = line.rstrip("\\n").split(";", 3)
                if len(fields) < 4 or fields[1] != "E":
                    continue
                rec = dict((k, v.strip('"')) for k, v in PAIR.findall(fields[3]))
                if SUCCESS_ONLY and rec.get("Exit_status", "0") != "0":
                    continue
                try:
                    asked = seconds(rec["Resource_List.walltime"])
                    used = seconds(rec["resources_used.walltime"])
                    ncpus = int(rec.get("Resource_List.ncpus", 1))
                except (KeyError, ValueError):
                    continue
                if asked <= 0:
                    continue
                entry = users.setdefault(rec.get("user", "?"), [[], 0.0])
                entry[0].append(min(used / float(asked), 1.0))
                entry[1] += ncpus * max(asked - used, 0) / 3600.0
    print("%-16s %6s %10s %18s" % ("user", "jobs", "median", "unused core-hours"))
    rows = [(u, v) for u, v in users.items() if len(v[0]) >= MIN_JOBS]
    for user, (ratios, wasted) in sorted(rows, key=lambda kv: -kv[1][1]):
        ratios.sort()
        median = ratios[len(ratios) // 2]
        print("%-16s %6d %9.0f%% %18.1f" % (user, len(ratios), 100 * median, wasted))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
''',
    install='''cp walltime-accuracy-by-user.py /usr/local/sbin/pbs-walltime-accuracy
chmod 755 /usr/local/sbin/pbs-walltime-accuracy
pbs-walltime-accuracy /var/spool/pbs/server_priv/accounting/202701*''',
    tests=[dict(name="ranking", cfg={"MIN_JOBS": 1}, files={"{tmp}/a": "".join('01/01/2027 10:00:00;E;%d.s;user=%s queue=workq Resource_List.ncpus=4 Resource_List.walltime=%s resources_used.walltime=%s Exit_status=%d\n' % t for t in [(1, "alice", "10:00:00", "01:00:00", 0), (2, "bob", "02:00:00", "01:45:00", 0), (3, "alice", "10:00:00", "00:10:00", 1)])}, args=["{tmp}/a"],
                stdout=r"alice\s+1\s+10%\s+36\.0\nbob\s+1\s+88%\s+1\.0"),
           dict(name="min jobs filter", files={"{tmp}/a": '01/01/2027 10:00:00;E;1.s;user=alice Resource_List.ncpus=4 Resource_List.walltime=10:00:00 resources_used.walltime=01:00:00 Exit_status=0\n'}, args=["{tmp}/a"], check=["'alice' not in out", "'median' in out"]),
           dict(name="usage", args=[], expect_exit=2, stderr="usage")],
    caveats=["Shrink-to-fit jobs and jobs whose walltime was altered after submission show the final value, not what the user first asked for."],
    keywords=["pbs walltime accuracy", "pbs users overestimate walltime", "pbs backfill efficiency report", "pbs requested vs used walltime"],
    related=["core-hours-by-account", "pending-reasons-summary", "append-usage-summary-to-job-output"],
),
]
