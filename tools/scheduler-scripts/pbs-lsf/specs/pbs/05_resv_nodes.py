SCRIPTS = [
dict(
    slug="cap-reservation-size-and-duration",
    title="Cap the size and length of PBS reservations",
    description="PBS resvsub hook that rejects advance reservations that are too long, too large or start too far ahead for ordinary users, leaving operators unrestricted.",
    event="resvsub", category="reservations-maintenance",
    summary="An unrestricted pbs_rsub lets one user fence off the cluster for a week. This hook bounds what a user reservation can take: how many cores, for how long and how far in the future.",
    how=["Reads the reservation's start time, duration and select statement.",
         "Rejects reservations longer than MAX_HOURS, larger than MAX_CORES or starting more than MAX_DAYS_AHEAD from now.",
         "Skips all checks for users in OPERATORS."],
    config=[("MAX_HOURS", 24, "Longest user reservation in hours."),
            ("MAX_CORES", 512, "Most cores a user reservation may hold."),
            ("MAX_DAYS_AHEAD", 30, "Furthest ahead a user reservation may start."),
            ("OPERATORS", ["root"], "Users who may create any reservation.")],
    imports="import time",
    body='''
def _cores(resv):
    try:
        sel = resv.Resource_List["select"]
    except Exception:
        sel = None
    total = 0
    for part in str(sel or "").split("+"):
        fields = part.split(":")
        if not fields or not fields[0]:
            continue
        count = int(fields.pop(0)) if fields[0].isdigit() else 1
        ncpus = 1
        for f in fields:
            if f.startswith("ncpus="):
                ncpus = int(f.split("=", 1)[1])
        total += count * ncpus
    return total


def main(e):
    if e.requestor in OPERATORS:
        e.accept()
    resv = e.resv
    dur = resv.reserve_duration
    if dur is not None and int(dur) > MAX_HOURS * 3600:
        e.reject("Reservations are limited to %d hours." % MAX_HOURS)
    start = resv.reserve_start
    if start is not None and int(start) > time.time() + MAX_DAYS_AHEAD * 86400:
        e.reject("Reservations can start at most %d days ahead." % MAX_DAYS_AHEAD)
    cores = _cores(resv)
    if cores > MAX_CORES:
        e.reject("Reservation asks for %d cores; the limit is %d."
                 % (cores, MAX_CORES))
    e.accept()
''',
    tests=[dict(name="ok", now=1800000000, resv={"reserve_start": 1800003600, "reserve_duration": 7200, "Resource_List": {"select": "2:ncpus=32"}}, expect="accept"),
           dict(name="too long", now=1800000000, resv={"reserve_start": 1800003600, "reserve_duration": 400000, "Resource_List": {"select": "2:ncpus=32"}}, expect="reject", match="24 hours"),
           dict(name="too big", now=1800000000, resv={"reserve_start": 1800003600, "reserve_duration": 7200, "Resource_List": {"select": "64:ncpus=32"}}, expect="reject", match="2048 cores"),
           dict(name="too far", now=1800000000, resv={"reserve_start": 1900000000, "reserve_duration": 7200}, expect="reject", match="30 days"),
           dict(name="operator", requestor="root", now=1800000000, resv={"reserve_duration": 999999}, expect="accept")],
    caveats=["A reservation given as start and end without a duration may not carry reserve_duration at resvsub time on every version; test with pbs_rsub -R ... -E ... before relying on the length check."],
    keywords=["pbs_rsub limits", "pbs reservation max duration", "pbs resvsub hook", "pbs restrict advance reservations"],
    related=["restrict-reservation-creators", "lock-reservation-times", "hold-jobs-crossing-maintenance"],
),
dict(
    slug="restrict-reservation-creators",
    title="Restrict who can create PBS reservations",
    description="PBS resvsub hook that allows advance reservations only from listed users or Unix groups and blocks standing reservations for everyone else.",
    event="resvsub", category="reservations-maintenance",
    summary="Reservations take resources out of the scheduler's hands, so most sites want them created by staff or by a few trusted project leads. This hook applies a user and group allow list with a useful message.",
    how=["Accepts requestors in ALLOWED_USERS or in a group from ALLOWED_GROUPS.",
         "Rejects everyone else with the contact to ask.",
         "Rejects standing (recurring) reservations unless the requestor is in STANDING_USERS."],
    config=[("ALLOWED_USERS", ["root"], "Users who may create reservations."),
            ("ALLOWED_GROUPS", ["hpcstaff"], "Unix groups whose members may create reservations."),
            ("STANDING_USERS", ["root"], "Users who may create standing reservations."),
            ("CONTACT", "the administrators", "Who to ask for a reservation.")],
    imports="import grp;import pwd",
    body='''
def _in_groups(user, groups):
    try:
        primary = grp.getgrgid(pwd.getpwnam(user).pw_gid).gr_name
    except KeyError:
        primary = None
    for name in groups:
        if name == primary:
            return True
        try:
            if user in grp.getgrnam(name).gr_mem:
                return True
        except KeyError:
            pass
    return False


def main(e):
    user = e.requestor
    if user not in ALLOWED_USERS and not _in_groups(user, ALLOWED_GROUPS):
        e.reject("You are not allowed to create reservations. Ask %s." % CONTACT)
    resv = e.resv
    if (resv.reserve_standing or resv.reserve_rrule) and user not in STANDING_USERS:
        e.reject("Standing reservations can only be created by %s." % CONTACT)
    e.accept()
''',
    tests=[dict(name="allowed user", requestor="root", resv={}, expect="accept"),
           dict(name="not allowed", requestor="alice", resv={}, expect="reject", match="not allowed"),
           dict(name="allowed by group", requestor="daemon", cfg={"ALLOWED_GROUPS": ["daemon"]}, resv={}, expect="accept"),
           dict(name="standing blocked", requestor="daemon", cfg={"ALLOWED_GROUPS": ["daemon"]}, resv={"reserve_rrule": "FREQ=DAILY;COUNT=5"}, expect="reject", match="Standing")],
    caveats=["The server's acl_resv_users and acl_resv_groups give the same allow list natively; the hook adds the standing-reservation rule and the message."],
    keywords=["pbs who can create reservations", "pbs acl_resv_users", "pbs standing reservation restrict", "pbs_rsub permission"],
    related=["cap-reservation-size-and-duration", "lock-reservation-times", "submission-freeze-switch"],
),
dict(
    slug="lock-reservation-times",
    title="Stop users extending PBS reservations",
    description="PBS modifyresv hook that rejects pbs_ralter requests from ordinary users that lengthen a reservation or move its end later than originally granted.",
    event="modifyresv", category="reservations-maintenance",
    summary="Limits checked when a reservation is created can be undone with pbs_ralter. This hook lets users shorten a reservation but not extend it.",
    how=["Ignores requests from the server, scheduler and listed operators.",
         "Compares the new end time and duration in the request with the reservation's current values.",
         "Rejects the change if either grows."],
    config=[("OPERATORS", ["root"], "Users who may alter reservations freely.")],
    body=SYSREQ + '''
def _grew(new, old):
    return new is not None and old is not None and int(new) > int(old)


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    new, old = e.resv, e.resv_o
    if _grew(new.reserve_end, old.reserve_end) or \\
            _grew(new.reserve_duration, old.reserve_duration):
        e.reject("Reservations can be shortened but not extended. Ask the "
                 "operators if you need more time.")
    e.accept()
''',
    tests=[dict(name="shorten", resv={"reserve_end": 1800003600}, resv_o={"reserve_end": 1800007200}, expect="accept"),
           dict(name="extend end", resv={"reserve_end": 1800009999}, resv_o={"reserve_end": 1800007200}, expect="reject", match="not extended"),
           dict(name="extend duration", resv={"reserve_duration": 9000}, resv_o={"reserve_duration": 7200}, expect="reject"),
           dict(name="operator", requestor="root", resv={"reserve_end": 1800009999}, resv_o={"reserve_end": 1800007200}, expect="accept")],
    caveats=["The modifyresv event exists in current OpenPBS; older PBS Professional versions do not have it."],
    keywords=["pbs_ralter restrict", "pbs modifyresv hook", "pbs extend reservation", "pbs reservation end time change"],
    related=["cap-reservation-size-and-duration", "restrict-reservation-creators", "restrict-qalter-walltime-increase"],
),
dict(
    slug="hold-jobs-crossing-maintenance",
    title="Keep PBS jobs from running into a maintenance window",
    description="PBS runjob hook that refuses to start a job whose walltime would overlap a maintenance window listed in a file, and defers it to the window's end.",
    event="runjob", category="reservations-maintenance",
    summary="Jobs that are still running when maintenance starts have to be killed. This hook checks each job start against a file of planned windows and makes jobs that would not finish in time wait until afterwards.",
    how=["Reads maintenance windows as start and end epoch times from a text file.",
         "Computes when the job would end if started now, using its walltime or a default.",
         "If that overlaps a window, sets Execution_Time to the window's end and rejects the run request."],
    config=[("WINDOWS_FILE", "/var/spool/pbs/site/maintenance_windows", "Lines of 'start_epoch end_epoch [comment]'. Generate with date +%s."),
            ("ASSUMED_WALLTIME", "24:00:00", "Walltime assumed for jobs that have none."),
            ("EXEMPT_QUEUES", ["maint"], "Queues allowed to run during maintenance.")],
    imports="import time",
    body=RL + '''
def _windows():
    out = []
    try:
        with open(WINDOWS_FILE) as fh:
            for line in fh:
                parts = line.split("#", 1)[0].split()
                if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                    out.append((int(parts[0]), int(parts[1])))
    except (IOError, OSError):
        pass
    return out


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES:
        e.accept()
    now = time.time()
    wt = _rl(job, "walltime")
    end = now + int(wt if wt is not None else pbs.duration(ASSUMED_WALLTIME))
    for start, stop in _windows():
        if now < stop and end > start:
            job.Execution_Time = stop
            e.reject("job would run into maintenance starting %s; deferred "
                     "until it ends" % time.strftime("%Y-%m-%d %H:%M",
                                                     time.localtime(start)))
    e.accept()
''',
    tests=[dict(name="no windows file", cfg={"WINDOWS_FILE": "{tmp}/none"}, now=1800000000, job={"Resource_List": {"walltime": "10:00:00"}}, expect="accept"),
           dict(name="finishes before", cfg={"WINDOWS_FILE": "{tmp}/w"}, files={"{tmp}/w": "1800050000 1800090000 quarterly\n"}, now=1800000000, job={"Resource_List": {"walltime": "10:00:00"}}, expect="accept"),
           dict(name="overlaps", cfg={"WINDOWS_FILE": "{tmp}/w"}, files={"{tmp}/w": "# comment\n1800020000 1800090000 quarterly\n"}, now=1800000000, job={"Resource_List": {"walltime": "10:00:00"}}, expect="reject", match="maintenance", check=["int(job.Execution_Time) == 1800090000"]),
           dict(name="exempt queue", cfg={"WINDOWS_FILE": "{tmp}/w"}, files={"{tmp}/w": "1800020000 1800090000\n"}, now=1800000000, job={"queue": "maint", "Resource_List": {"walltime": "10:00:00"}}, expect="accept")],
    caveats=["PBS dedicated time (the dedicated_time file) is the built-in way to do this and lets the scheduler plan around the window; use the hook when you need per-queue exemptions or cannot use dedicated time.",
             "Deferred jobs get a start time and show state W until the window ends."],
    keywords=["pbs maintenance window jobs", "pbs dedicated time alternative", "pbs runjob hook reject", "pbs drain before maintenance"],
    related=["submission-freeze-switch", "defer-large-jobs-to-off-hours", "enable-shrink-to-fit"],
),
dict(
    slug="submission-freeze-switch",
    title="Freeze PBS job submission with a flag file",
    description="PBS queuejob hook that rejects all new submissions while a flag file exists and shows users the message written in that file, for outages and upgrades.",
    event="queuejob", category="reservations-maintenance",
    summary="During a filesystem outage or an upgrade you want to stop new jobs arriving without stopping the server or editing every queue. Touching one file turns submissions off, and its contents tell users why.",
    how=["Checks whether FLAG_FILE exists.",
         "If it does, rejects the submission with the first line of the file, or a default message.",
         "Lets users in EXEMPT_USERS and queues in EXEMPT_QUEUES through."],
    config=[("FLAG_FILE", "/var/spool/pbs/site/NOSUBMIT", "Submissions are refused while this file exists."),
            ("DEFAULT_MESSAGE", "Job submission is temporarily disabled for maintenance.", "Message used when the flag file is empty."),
            ("EXEMPT_USERS", ["root"], "Users who can still submit."),
            ("EXEMPT_QUEUES", ["maint"], "Queues that stay open.")],
    imports="import os",
    body=QN + '''
def main(e):
    if not os.path.exists(FLAG_FILE):
        e.accept()
    if e.requestor in EXEMPT_USERS or _qname(e.job) in EXEMPT_QUEUES:
        e.accept()
    message = DEFAULT_MESSAGE
    try:
        with open(FLAG_FILE) as fh:
            first = fh.readline().strip()
            if first:
                message = first
    except (IOError, OSError):
        pass
    e.reject(message)
''',
    tests=[dict(name="open", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, job={}, expect="accept"),
           dict(name="frozen with message", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, files={"{tmp}/NOSUBMIT": "Scratch filesystem is down until 14:00.\n"}, job={}, expect="reject", match="Scratch filesystem"),
           dict(name="frozen default", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, files={"{tmp}/NOSUBMIT": ""}, job={}, expect="reject", match="temporarily disabled"),
           dict(name="root exempt", requestor="root", cfg={"FLAG_FILE": "{tmp}/NOSUBMIT"}, files={"{tmp}/NOSUBMIT": "x"}, job={}, expect="accept")],
    keywords=["pbs disable job submission", "pbs stop qsub during maintenance", "pbs queue enabled false all", "pbs outage message users"],
    related=["hold-jobs-crossing-maintenance", "block-suspended-users", "restrict-reservation-creators"],
),
# --------------------------------------------------------------- licenses
dict(
    slug="require-license-request",
    title="Add missing license requests to PBS jobs",
    description="PBS queuejob hook that maps the software a job declares to a license resource and adds or requires that resource, so licensed jobs wait for a free seat.",
    event="queuejob", category="licenses",
    summary="A job that starts without a license seat sits idle on its nodes or fails after queueing for hours. If jobs request the license as a resource, the scheduler only starts them when a seat is free.",
    how=["Reads the job's software resource (qsub -l software=name).",
         "Looks the name up in LICENSE_MAP to find the license resource and the seats per job.",
         "Adds the license resource to the job if it is missing, or rejects when AUTO_ADD is False."],
    config=[("LICENSE_MAP", {"solver": ["lic_solver", 1]}, "Map of software name to [license resource, seats per job]."),
            ("AUTO_ADD", True, "Add the license request automatically instead of rejecting.")],
    custom=["lic_solver"],
    body=RL + '''
def main(e):
    job = e.job
    software = _rl(job, "software")
    if not software or str(software) not in LICENSE_MAP:
        e.accept()
    resource, seats = LICENSE_MAP[str(software)]
    if _rl(job, resource):
        e.accept()
    if not AUTO_ADD:
        e.reject("Jobs using %s must request a license: add -l %s=%d"
                 % (software, resource, seats))
    job.Resource_List[resource] = seats
    e.accept()
''',
    tests=[dict(name="no software", job={}, expect="accept", check=["job.Resource_List['lic_solver'] is None"]),
           dict(name="added", job={"Resource_List": {"software": "solver"}}, expect="accept", check=["job.Resource_List['lic_solver'] == 1"]),
           dict(name="already requested", job={"Resource_List": {"software": "solver", "lic_solver": 4}}, expect="accept", check=["job.Resource_List['lic_solver'] == 4"]),
           dict(name="reject mode", cfg={"AUTO_ADD": False}, job={"Resource_List": {"software": "solver"}}, expect="reject", match="lic_solver=1")],
    caveats=["The license resource must be a server-level consumable that the scheduler knows (listed on the resources: line of sched_config) and is fed by server_dyn_res or a static count.",
             "It relies on users declaring -l software=; jobs that do not are not caught."],
    keywords=["pbs license resource", "pbs flexlm job request", "pbs -l software", "pbs job fails no license"],
    related=["license-count-for-server-dyn-res", "require-account-string", "default-mem-per-cpu"],
),
dict(
    slug="license-count-for-server-dyn-res",
    title="Report free FlexLM licenses to the PBS scheduler",
    description="PBS admin utility in Python for server_dyn_res: runs lmutil lmstat for one feature and prints the number of free seats for the PBS scheduler to read.",
    kind="admin utility", category="licenses",
    summary="The PBS scheduler can query a script each cycle for the current value of a resource. This one asks the FlexLM server how many seats of a feature are free and prints that number, minus an optional reserve for users outside PBS.",
    how=["Runs lmutil lmstat -f FEATURE against the configured license server.",
         "Parses the issued and in-use totals from the 'Users of' line.",
         "Prints free seats minus RESERVE, never below zero; prints 0 if the license server cannot be reached."],
    config=[("LMUTIL", "/opt/flexlm/bin/lmutil", "Path to lmutil."),
            ("LICENSE_SERVER", "27000@licserver", "port@host of the license server."),
            ("RESERVE", 0, "Seats to keep back for interactive users outside PBS."),
            ("TIMEOUT", 10, "Seconds to wait for lmutil.")],
    imports="import re;import subprocess;import sys",
    body='''
def free_seats(feature):
    try:
        out = subprocess.run([LMUTIL, "lmstat", "-c", LICENSE_SERVER, "-f", feature],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=TIMEOUT, universal_newlines=True).stdout
    except Exception:
        return 0
    m = re.search(r"Users of %s:\\s+\\(Total of (\\d+) licenses? issued;\\s+"
                  r"Total of (\\d+) licenses? in use\\)" % re.escape(feature), out)
    if not m:
        return 0
    return max(int(m.group(1)) - int(m.group(2)) - RESERVE, 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.stderr.write("usage: %s FEATURE\\n" % sys.argv[0])
        sys.exit(2)
    print(free_seats(sys.argv[1]))
''',
    install='''cp license-count-for-server-dyn-res.py /var/spool/pbs/site/lic_count.py
chmod 755 /var/spool/pbs/site/lic_count.py
qmgr -c "create resource lic_solver type=long"
# $PBS_HOME/sched_priv/sched_config: add lic_solver to the "resources:" line, then
server_dyn_res: "lic_solver !/var/spool/pbs/site/lic_count.py solver"
# make the scheduler re-read its configuration
kill -HUP $(cat /var/spool/pbs/sched_priv/sched.lock)''',
    tests=[dict(name="free seats", cfg={"LMUTIL": "{tmp}/bin/lmutil"}, stubs={"lmutil": "echo 'Users of solver:  (Total of 10 licenses issued;  Total of 3 licenses in use)'"}, args=["solver"], stdout=r"^7\n$"),
           dict(name="reserve", cfg={"LMUTIL": "{tmp}/bin/lmutil", "RESERVE": 2}, stubs={"lmutil": "echo 'Users of solver:  (Total of 10 licenses issued;  Total of 9 licenses in use)'"}, args=["solver"], stdout=r"^0\n$"),
           dict(name="server down", cfg={"LMUTIL": "{tmp}/bin/lmutil"}, stubs={"lmutil": "echo 'lmgrd is not running'; exit 1"}, args=["solver"], stdout=r"^0\n$"),
           dict(name="usage", args=[], expect_exit=2, stderr="usage")],
    caveats=["The scheduler runs this script every cycle and waits for it. Keep TIMEOUT short, or cache the result in a file refreshed by cron.",
             "Seats taken between the query and job start are not seen; expect an occasional job to start without a license."],
    keywords=["pbs server_dyn_res license", "pbs flexlm lmstat script", "pbs dynamic license resource", "pbs sched_config server_dyn_res example"],
    related=["require-license-request", "summarize-offline-nodes", "core-hours-by-account"],
),
# ------------------------------------------------------- node setup/cleanup
dict(
    slug="create-job-scratch-dir",
    title="Create a per-job scratch directory on PBS nodes",
    description="PBS execjob_begin and execjob_launch hook that creates a private scratch directory for each job on every node and exports its path to the job.",
    event="execjob_begin,execjob_launch", category="node-setup-cleanup",
    summary="Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns. A directory per job, owned by the job's user, keeps runs apart and makes cleanup a single delete.",
    how=["At job begin on each node, creates SCRATCH_ROOT/<jobid> with mode 0700 and gives it to the job's user.",
         "Rejects the job start and requeues the job if the directory cannot be created.",
         "At launch, sets the variable named in ENV_NAME to that path in the job's environment."],
    config=[("SCRATCH_ROOT", "/local/scratch", "Node-local directory that holds per-job directories."),
            ("ENV_NAME", "JOB_SCRATCH", "Environment variable that carries the path."),
            ("CHOWN", True, "Change ownership to the job's user (needs root; set False only for testing).")],
    imports="import os;import pwd",
    body=OWNER + '''
def main(e):
    job = e.job
    path = os.path.join(SCRATCH_ROOT, str(job.id))
    if e.type == pbs.EXECJOB_LAUNCH:
        if os.path.isdir(path):
            e.env[ENV_NAME] = path
        e.accept()
    try:
        if not os.path.isdir(path):
            os.mkdir(path, 0o700)
        if CHOWN:
            pw = pwd.getpwnam(_owner(job))
            os.chown(path, pw.pw_uid, pw.pw_gid)
    except (OSError, KeyError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot create %s: %s"
                      % (e.hook_name, path, exc))
        job.rerun()
        e.reject("cannot create job scratch directory on %s"
                 % pbs.get_local_nodename())
    e.accept()
''',
    tests=[dict(name="created", cfg={"SCRATCH_ROOT": "{tmp}/scr", "CHOWN": False}, dirs=["{tmp}/scr"], job={"id": "55.pbs-server", "euser": "alice"}, expect="accept", check=["os.path.isdir(tmp + '/scr/55.pbs-server')", "oct(os.stat(tmp + '/scr/55.pbs-server').st_mode)[-3:] == '700'"]),
           dict(name="root missing", cfg={"SCRATCH_ROOT": "{tmp}/nope", "CHOWN": False}, job={"id": "55.pbs-server", "euser": "alice"}, expect="reject", match="scratch", check=["job._rerun", "'cannot create' in joblog"]),
           dict(name="launch exports", event="execjob_launch", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, dirs=["{tmp}/scr/55.pbs-server"], job={"id": "55.pbs-server"}, expect="accept", check=["e.env['JOB_SCRATCH'] == tmp + '/scr/55.pbs-server'"]),
           dict(name="launch without dir", event="execjob_launch", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, job={"id": "55.pbs-server"}, expect="accept", check=["'JOB_SCRATCH' not in e.env"])],
    caveats=["PBS can already give each job a private TMPDIR under $tmpdir in the MoM config; use this hook when you need a different location, name or lifetime."],
    keywords=["pbs per job scratch directory", "pbs prologue mkdir scratch", "pbs local scratch hook", "pbs tmpdir per job"],
    related=["remove-job-scratch-dir", "publish-scratch-free-space", "clean-old-scratch-at-startup"],
),
dict(
    slug="remove-job-scratch-dir",
    title="Remove the per-job scratch directory when a PBS job ends",
    description="PBS execjob_end hook that deletes the job's private scratch directory on every node after the job finishes, with guards against deleting the wrong path.",
    event="execjob_end", category="node-setup-cleanup", alarm=300,
    summary="Local scratch fills up within days if job directories are not removed, and the next job then fails with no space. This hook removes each job's directory as the job leaves the node.",
    how=["Builds the path SCRATCH_ROOT/<jobid> for the ending job.",
         "Refuses to act unless the path is a real directory directly under SCRATCH_ROOT and not a symbolic link.",
         "Removes the tree and logs failures against the job without blocking job end."],
    config=[("SCRATCH_ROOT", "/local/scratch", "Node-local directory that holds per-job directories."),
            ("KEEP_ON_FAILURE", False, "Keep the directory when the job exited non-zero, for debugging.")],
    imports="import os;import shutil",
    body='''
def main(e):
    job = e.job
    jid = str(job.id)
    path = os.path.join(SCRATCH_ROOT, jid)
    safe = (jid and "/" not in jid and jid not in (".", "..") and
            os.path.isdir(path) and not os.path.islink(path) and
            os.path.dirname(os.path.realpath(path)) == os.path.realpath(SCRATCH_ROOT))
    if not safe:
        e.accept()
    if KEEP_ON_FAILURE and job.Exit_status not in (None, 0):
        pbs.logjobmsg(jid, "%s: keeping %s (exit status %s)"
                      % (e.hook_name, path, job.Exit_status))
        e.accept()
    try:
        shutil.rmtree(path)
    except OSError as exc:
        pbs.logjobmsg(jid, "%s: could not remove %s: %s" % (e.hook_name, path, exc))
    e.accept()
''',
    tests=[dict(name="removed", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, files={"{tmp}/scr/55.pbs-server/data/x": "1"}, job={"id": "55.pbs-server"}, expect="accept", check=["not os.path.exists(tmp + '/scr/55.pbs-server')", "os.path.isdir(tmp + '/scr')"]),
           dict(name="kept on failure", cfg={"SCRATCH_ROOT": "{tmp}/scr", "KEEP_ON_FAILURE": True}, files={"{tmp}/scr/55.pbs-server/x": "1"}, job={"id": "55.pbs-server", "Exit_status": 1}, expect="accept", check=["os.path.exists(tmp + '/scr/55.pbs-server/x')", "'keeping' in joblog"]),
           dict(name="nothing there", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, dirs=["{tmp}/scr"], job={"id": "56.pbs-server"}, expect="accept", check=["joblog == ''"])],
    caveats=["Deleting millions of small files can take longer than the default hook alarm; the install line raises it to 300 seconds."],
    keywords=["pbs epilogue clean scratch", "pbs delete job scratch", "pbs local disk full after jobs", "pbs execjob_end hook cleanup"],
    related=["create-job-scratch-dir", "clean-user-files-in-tmp", "clean-old-scratch-at-startup"],
),
dict(
    slug="clean-old-scratch-at-startup",
    title="Remove stale scratch directories when PBS MoM starts",
    description="PBS exechost_startup hook that deletes per-job scratch directories older than a set age when MoM starts, catching what crashed jobs left behind.",
    event="exechost_startup", category="node-setup-cleanup", alarm=600,
    summary="When a node crashes or MoM is killed, the end-of-job cleanup never runs and scratch directories pile up. This hook sweeps old ones each time MoM starts.",
    how=["Lists the entries directly under SCRATCH_ROOT.",
         "Skips symbolic links, names in KEEP and anything modified within MAX_AGE_DAYS.",
         "Removes the rest and logs a count."],
    config=[("SCRATCH_ROOT", "/local/scratch", "Node-local directory that holds per-job directories."),
            ("MAX_AGE_DAYS", 14, "Only remove directories not modified for this long. Keep it above your longest walltime."),
            ("KEEP", ["lost+found"], "Entry names never removed.")],
    imports="import os;import shutil;import time",
    body='''
def main(e):
    removed = 0
    cutoff = time.time() - MAX_AGE_DAYS * 86400
    try:
        names = os.listdir(SCRATCH_ROOT)
    except OSError:
        e.accept()
    for name in names:
        path = os.path.join(SCRATCH_ROOT, name)
        if name in KEEP or os.path.islink(path) or not os.path.isdir(path):
            continue
        try:
            if os.stat(path).st_mtime < cutoff:
                shutil.rmtree(path)
                removed += 1
        except OSError:
            pass
    if removed:
        pbs.logmsg(pbs.LOG_DEBUG, "%s: removed %d stale scratch directories"
                   % (e.hook_name, removed))
    e.accept()
''',
    tests=[dict(name="old removed, new kept", cfg={"SCRATCH_ROOT": "{tmp}/scr", "MAX_AGE_DAYS": 0}, files={"{tmp}/scr/1.s/x": "1", "{tmp}/scr/lost+found/y": "1"}, now=4102444800, expect="accept", check=["not os.path.exists(tmp + '/scr/1.s')", "os.path.exists(tmp + '/scr/lost+found')", "'removed 1' in log"]),
           dict(name="recent kept", cfg={"SCRATCH_ROOT": "{tmp}/scr"}, files={"{tmp}/scr/1.s/x": "1"}, expect="accept", check=["os.path.exists(tmp + '/scr/1.s/x')", "log == ''"]),
           dict(name="no scratch root", cfg={"SCRATCH_ROOT": "{tmp}/none"}, expect="accept")],
    caveats=["MoM can be restarted while jobs keep running; the age test is the only protection for their directories, so do not lower MAX_AGE_DAYS below the longest job."],
    keywords=["pbs stale scratch cleanup", "pbs exechost_startup hook", "pbs node local disk full", "pbs orphan job directories"],
    related=["remove-job-scratch-dir", "create-job-scratch-dir", "publish-scratch-free-space"],
),
dict(
    slug="kill-stray-user-processes",
    title="Kill processes a PBS job left behind on the node",
    description="PBS execjob_end hook that finds processes still carrying the ended job's PBS_JOBID in their environment and kills them, so they cannot disturb later jobs.",
    event="execjob_end", category="node-setup-cleanup",
    summary="Daemonized helpers and background tasks can outlive the job that started them and steal CPU and memory from the next job on the node. This hook removes whatever still belongs to the job that just ended.",
    how=["Scans /proc for processes owned by the job's user.",
         "Keeps those whose environment has PBS_JOBID equal to the ended job.",
         "Sends SIGKILL to each and logs the PIDs against the job."],
    config=[("PROC", "/proc", "Location of procfs."),
            ("MIN_UID", 1000, "Never touch processes of users below this UID."),
            ("DRY_RUN", False, "Log what would be killed without killing it.")],
    imports="import os;import pwd;import signal",
    body=OWNER + '''
def _env_jobid(pid):
    try:
        with open(os.path.join(PROC, pid, "environ"), "rb") as fh:
            for item in fh.read().split(b"\\0"):
                if item.startswith(b"PBS_JOBID="):
                    return item.split(b"=", 1)[1].decode("ascii", "replace")
    except (IOError, OSError):
        pass
    return None


def main(e):
    job = e.job
    jid = str(job.id)
    try:
        uid = pwd.getpwnam(_owner(job)).pw_uid
    except KeyError:
        e.accept()
    if uid < MIN_UID:
        e.accept()
    victims = []
    for pid in os.listdir(PROC):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            if os.stat(os.path.join(PROC, pid)).st_uid != uid:
                continue
        except OSError:
            continue
        if _env_jobid(pid) == jid:
            victims.append(int(pid))
    for pid in victims:
        if not DRY_RUN:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    if victims:
        pbs.logjobmsg(jid, "%s: %s leftover processes: %s"
                      % (e.hook_name, "found" if DRY_RUN else "killed",
                         " ".join(str(p) for p in victims)))
    e.accept()
''',
    tests=[dict(name="finds leftovers (dry run)", cfg={"PROC": "{tmp}/proc", "MIN_UID": 0, "DRY_RUN": True}, files={"{tmp}/proc/9001/environ": "A=1\0PBS_JOBID=123.pbs-server\0", "{tmp}/proc/9002/environ": "PBS_JOBID=7.pbs-server\0", "{tmp}/proc/self/environ": "x"}, job={"euser": "root"}, expect="accept", check=["'found leftover processes: 9001' in joblog"]),
           dict(name="nothing left", cfg={"PROC": "{tmp}/proc", "MIN_UID": 0, "DRY_RUN": True}, files={"{tmp}/proc/9002/environ": "PBS_JOBID=7.pbs-server\0"}, job={"euser": "root"}, expect="accept", check=["joblog == ''"]),
           dict(name="system user skipped", cfg={"PROC": "{tmp}/proc", "DRY_RUN": True}, files={"{tmp}/proc/9001/environ": "PBS_JOBID=123.pbs-server\0"}, job={"euser": "root"}, expect="accept", check=["joblog == ''"])],
    caveats=["Processes that wipe their environment are not found. The PBS cgroups hook is the dependable way to track and kill job processes; use this where cgroups are not in use.",
             "Sessions started by ssh outside PBS carry no PBS_JOBID and are deliberately left alone."],
    keywords=["pbs kill leftover processes", "pbs epilogue cleanup processes", "pbs orphan processes after job", "pbs node dirty after job"],
    related=["kill-leftover-gpu-processes", "clean-user-files-in-tmp", "detect-load-without-jobs"],
),
dict(
    slug="clean-user-files-in-tmp",
    title="Clean a user's /tmp and /dev/shm files after PBS jobs",
    description="PBS execjob_end hook that removes the job owner's files from /tmp and /dev/shm once that user has no processes left on the node.",
    event="execjob_end", category="node-setup-cleanup", alarm=120,
    summary="Files left in /dev/shm consume memory until the node reboots, and /tmp fills until jobs fail. This hook clears a user's files when their last process on the node is gone, so concurrent jobs of the same user are not disturbed.",
    how=["Looks up the UID of the job's user and skips system accounts.",
         "Checks /proc and does nothing if the user still has a process on the node.",
         "Removes top-level entries owned by that user in each directory of CLEAN_DIRS."],
    config=[("CLEAN_DIRS", ["/tmp", "/dev/shm", "/var/tmp"], "Directories to clean."),
            ("PROC", "/proc", "Location of procfs."),
            ("MIN_UID", 1000, "Never clean files of users below this UID.")],
    imports="import os;import pwd;import shutil",
    body=OWNER + '''
def _has_processes(uid):
    for pid in os.listdir(PROC):
        if pid.isdigit() and int(pid) != os.getpid():
            try:
                if os.stat(os.path.join(PROC, pid)).st_uid == uid:
                    return True
            except OSError:
                pass
    return False


def main(e):
    try:
        uid = pwd.getpwnam(_owner(e.job)).pw_uid
    except KeyError:
        e.accept()
    if uid < MIN_UID or _has_processes(uid):
        e.accept()
    removed = 0
    for top in CLEAN_DIRS:
        try:
            names = os.listdir(top)
        except OSError:
            continue
        for name in names:
            path = os.path.join(top, name)
            try:
                if os.lstat(path).st_uid != uid:
                    continue
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path)
                else:
                    os.unlink(path)
                removed += 1
            except OSError:
                pass
    if removed:
        pbs.logjobmsg(str(e.job.id), "%s: removed %d leftover entries"
                      % (e.hook_name, removed))
    e.accept()
''',
    tests=[dict(name="cleaned", cfg={"CLEAN_DIRS": ["{tmp}/shm"], "PROC": "{tmp}/proc", "MIN_UID": 0}, dirs=["{tmp}/proc"], files={"{tmp}/shm/a": "1", "{tmp}/shm/d/b": "1"}, job={"euser": "root"}, expect="accept", check=["os.listdir(tmp + '/shm') == []", "'removed 2' in joblog"]),
           dict(name="user still active", cfg={"CLEAN_DIRS": ["{tmp}/shm"], "PROC": "{tmp}/proc", "MIN_UID": 0}, files={"{tmp}/shm/a": "1", "{tmp}/proc/77/stat": "x"}, job={"euser": "root"}, expect="accept", check=["os.path.exists(tmp + '/shm/a')"]),
           dict(name="system user", cfg={"CLEAN_DIRS": ["{tmp}/shm"], "PROC": "{tmp}/proc"}, dirs=["{tmp}/proc"], files={"{tmp}/shm/a": "1"}, job={"euser": "root"}, expect="accept", check=["os.path.exists(tmp + '/shm/a')"])],
    caveats=["A user logged in over ssh counts as having a process, so their files stay until they log out and another of their jobs ends."],
    keywords=["pbs clean /dev/shm after job", "pbs epilogue clean tmp", "pbs node memory used by shm", "pbs tmp full"],
    related=["remove-job-scratch-dir", "kill-stray-user-processes", "drop-page-cache-after-job"],
),
dict(
    slug="drop-page-cache-after-job",
    title="Drop the page cache after whole-node PBS jobs",
    description="PBS execjob_end hook that syncs and drops the Linux page cache after jobs in whole-node queues, so the next job starts with clean, free memory.",
    event="execjob_end", category="node-setup-cleanup", alarm=120,
    summary="After an I/O-heavy job most of a node's memory is page cache, spread unevenly over NUMA nodes. The next job then gets remote or fragmented memory and runs slower. Dropping the cache between whole-node jobs removes that run-to-run variation.",
    how=["Acts only for jobs in queues listed in WHOLE_NODE_QUEUES, where no other job shares the node.",
         "Calls sync, then writes DROP_VALUE to the drop_caches control file.",
         "Logs failures and never blocks job end."],
    config=[("WHOLE_NODE_QUEUES", ["wholenode", "mpi"], "Queues whose jobs have the node to themselves."),
            ("DROP_FILE", "/proc/sys/vm/drop_caches", "Kernel control file."),
            ("DROP_VALUE", "3", "1 = page cache, 2 = dentries and inodes, 3 = both.")],
    imports="import os",
    body='''
def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in WHOLE_NODE_QUEUES:
        e.accept()
    try:
        os.sync()
        with open(DROP_FILE, "w") as fh:
            fh.write(DROP_VALUE + "\\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot drop caches: %s" % (e.hook_name, exc))
    e.accept()
''',
    tests=[dict(name="dropped", cfg={"DROP_FILE": "{tmp}/drop"}, job={"queue": "mpi"}, expect="accept", check=["read(tmp + '/drop') == '3\\n'"]),
           dict(name="shared queue skipped", cfg={"DROP_FILE": "{tmp}/drop"}, job={"queue": "workq"}, expect="accept", check=["not os.path.exists(tmp + '/drop')"]),
           dict(name="write fails", cfg={"DROP_FILE": "{tmp}/nodir/drop"}, job={"queue": "mpi"}, expect="accept", check=["'cannot drop caches' in log"])],
    caveats=["On shared nodes this would slow down the other jobs' I/O, which is why the hook is limited to whole-node queues.",
             "Dropping caches on a node with a lot of dirty data can take tens of seconds."],
    keywords=["pbs drop caches epilogue", "pbs page cache between jobs", "pbs numa memory fragmentation", "pbs performance variation between runs"],
    related=["clean-user-files-in-tmp", "remove-job-scratch-dir", "set-cpu-governor-for-jobs"],
),
dict(
    slug="check-filesystems-before-job",
    title="Check required filesystems before a PBS job starts",
    description="PBS execjob_begin hook that verifies required mount points are mounted and writable on the node; if not, it offlines the node and requeues the job.",
    event="execjob_begin", category="node-setup-cleanup",
    summary="A node that lost its parallel filesystem mount accepts jobs and fails each one within seconds, draining the queue. This hook tests the mounts before every job and removes the node from service at the first failure.",
    how=["Checks that every path in REQUIRED_MOUNTS is a mount point.",
         "Optionally creates and removes a small file in each directory of WRITE_TEST_DIRS.",
         "On failure, offlines the node with a comment, flags the job for rerun and rejects the start."],
    config=[("REQUIRED_MOUNTS", ["/home", "/scratch"], "Paths that must be mount points."),
            ("WRITE_TEST_DIRS", [], "Directories where a write test is performed (as root)."),
            ("COMMENT_PREFIX", "fs-check: ", "Prefix of the vnode comment set when the node is offlined.")],
    imports="import os",
    body=OFFLINE + '''
def _problem():
    for path in REQUIRED_MOUNTS:
        if not os.path.ismount(path):
            return "%s is not mounted" % path
    for path in WRITE_TEST_DIRS:
        probe = os.path.join(path, ".pbs_fscheck.%d" % os.getpid())
        try:
            with open(probe, "w") as fh:
                fh.write("x")
            os.unlink(probe)
        except (IOError, OSError) as exc:
            return "%s is not writable (%s)" % (path, exc.strerror)
    return None


def main(e):
    reason = _problem()
    if reason is None:
        e.accept()
    _offline(e, reason)
    e.job.rerun()
    e.reject("%s on %s; job requeued" % (reason, pbs.get_local_nodename()))
''',
    tests=[dict(name="all good", cfg={"REQUIRED_MOUNTS": ["/"], "WRITE_TEST_DIRS": ["{tmp}"]}, job={}, expect="accept", check=["vnl['node001'].state is None"]),
           dict(name="not mounted", cfg={"REQUIRED_MOUNTS": ["{tmp}"]}, job={}, expect="reject", match="not mounted", check=["vnl['node001'].state == pbs.ND_OFFLINE", "job._rerun", "vnl['node001'].comment.startswith('fs-check: ')"]),
           dict(name="not writable", cfg={"REQUIRED_MOUNTS": [], "WRITE_TEST_DIRS": ["{tmp}/missing"]}, job={}, expect="reject", match="not writable")],
    caveats=["A hung NFS or Lustre mount can block the check itself until the hook alarm fires; PBS then treats the hook as failed according to its fail_action.",
             "Automounted paths are not mount points until first use; list the parent mount or use the write test instead."],
    keywords=["pbs check mount before job", "pbs prologue filesystem check", "pbs black hole node", "pbs offline node lustre not mounted"],
    related=["offline-node-on-failed-health-check", "create-job-scratch-dir", "rerun-job-on-node-failure"],
),
dict(
    slug="append-usage-summary-to-job-output",
    title="Append a resource usage summary to PBS job output",
    description="PBS execjob_epilogue hook that writes requested versus used walltime, CPU time and memory, with CPU efficiency, to the end of the job's stdout file.",
    event="execjob_epilogue", category="node-setup-cleanup",
    summary="Most users never run qstat -xf on a finished job, so they keep asking for ten times the memory and cores they use. Putting the numbers at the bottom of every output file makes over-requests visible.",
    how=["Runs only on the job's primary execution host.",
         "Reads requested and used walltime, CPU time, memory and ncpus from the job.",
         "Appends a short block to the job's stdout spool file, including CPU efficiency as cput / (walltime x ncpus)."],
    config=[("HEADER", "---- PBS job summary ----", "First line of the appended block."),
            ("SKIP_QUEUES", ["interactive"], "Queues whose jobs get no summary.")],
    imports="import os",
    body=RL + '''
def _ru(job, name):
    try:
        return job.resources_used[name]
    except Exception:
        return None


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if not job.in_ms_mom() or queue in SKIP_QUEUES or job.interactive:
        e.accept()
    path = job.stdout_file()
    if not path or not os.path.isfile(path):
        e.accept()
    wall, cput = _ru(job, "walltime"), _ru(job, "cput")
    ncpus = _ru(job, "ncpus") or _rl(job, "ncpus") or 1
    lines = [HEADER,
             "job id      : %s" % job.id,
             "walltime    : used %s of %s" % (wall, _rl(job, "walltime")),
             "memory      : used %s of %s" % (_ru(job, "mem"), _rl(job, "mem")),
             "cpu time    : %s on %s cores" % (cput, ncpus)]
    if wall and cput is not None and int(wall) > 0:
        eff = 100.0 * int(cput) / (int(wall) * int(ncpus))
        lines.append("cpu use     : %.0f%% of the requested cores" % eff)
    try:
        with open(path, "a") as fh:
            fh.write("\\n" + "\\n".join(lines) + "\\n")
    except (IOError, OSError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot write summary: %s" % (e.hook_name, exc))
    e.accept()
''',
    tests=[dict(name="summary written", files={"{tmp}/out": "hello\n"}, job={"_stdout": "{tmp}/out", "Resource_List": {"walltime": "02:00:00", "mem": "8gb", "ncpus": 4}, "resources_used": {"walltime": "01:00:00", "cput": "02:00:00", "mem": "1gb"}}, expect="accept",
                check=["'cpu use     : 50%' in read(tmp + '/out')", "read(tmp + '/out').startswith('hello')", "'used 1gb of 8gb' in read(tmp + '/out')"]),
           dict(name="sister node", files={"{tmp}/out": "hello\n"}, job={"_ms": False, "_stdout": "{tmp}/out"}, expect="accept", check=["read(tmp + '/out') == 'hello\\n'"]),
           dict(name="no stdout file", job={}, expect="accept"),
           dict(name="write error logged", job={"_stdout": "/proc/version", "resources_used": {"walltime": "10"}}, expect="accept", check=["'cannot write summary' in joblog"])],
    caveats=["job.stdout_file() returns the spool file only when output is spooled on the node; with direct-write output (qsub -k with the d option) check that the path is what you expect.",
             "resources_used in the epilogue reflects MoM's last poll and can be slightly behind the final accounting record."],
    keywords=["pbs job efficiency summary", "pbs epilogue print resources used", "pbs job output footer", "pbs memory requested vs used"],
    related=["write-job-end-record", "flag-oom-killed-jobs", "record-job-energy"],
),
dict(
    slug="rerun-job-on-node-failure",
    title="Requeue PBS jobs that exit with infrastructure error codes",
    description="PBS execjob_epilogue hook that requeues a job when its exit status is one of a list of codes reserved for node or filesystem faults, up to a retry limit.",
    event="execjob_epilogue", category="node-setup-cleanup",
    summary="When a job dies because the node lost a mount or a GPU, the user should not have to notice and resubmit. If your wrappers exit with agreed codes for such faults, this hook puts the job back in the queue.",
    how=["Runs on the primary execution host and reads the job's exit status.",
         "If the status is in RERUN_EXIT_CODES and the job has run fewer than MAX_RUNS times, flags it for rerun.",
         "Logs the decision against the job; jobs marked not rerunnable are left alone."],
    config=[("RERUN_EXIT_CODES", [75, 99], "Exit codes that mean 'infrastructure problem, try again' at your site."),
            ("MAX_RUNS", 3, "Give up after the job has run this many times.")],
    body='''
def main(e):
    job = e.job
    if not job.in_ms_mom() or job.Exit_status is None:
        e.accept()
    status = int(job.Exit_status)
    if status not in RERUN_EXIT_CODES:
        e.accept()
    rerunable = job.Rerunable
    if rerunable is not None and str(rerunable) in ("0", "False", "false", "n"):
        e.accept()
    runs = int(job.run_count or 1)
    if runs >= MAX_RUNS:
        pbs.logjobmsg(str(job.id), "%s: exit %d after %d runs, not requeueing"
                      % (e.hook_name, status, runs))
        e.accept()
    pbs.logjobmsg(str(job.id), "%s: exit %d, requeueing (run %d of %d)"
                  % (e.hook_name, status, runs, MAX_RUNS))
    job.rerun()
    e.accept()
''',
    tests=[dict(name="normal exit", job={"Exit_status": 0}, expect="accept", check=["not job._rerun"]),
           dict(name="infra code", job={"Exit_status": 99, "run_count": 1}, expect="accept", check=["job._rerun", "'requeueing' in joblog"]),
           dict(name="too many runs", job={"Exit_status": 99, "run_count": 3}, expect="accept", check=["not job._rerun", "'not requeueing' in joblog"]),
           dict(name="not rerunnable", job={"Exit_status": 99, "run_count": 1, "Rerunable": False}, expect="accept", check=["not job._rerun"])],
    caveats=["The exit codes are a site convention. Nothing in PBS sets 75 or 99; your job wrappers or applications must.",
             "A requeued job may land on the same bad node unless a health check has taken it offline."],
    keywords=["pbs requeue job on failure", "pbs job.rerun epilogue", "pbs automatic resubmit", "pbs exit code requeue"],
    related=["check-filesystems-before-job", "tolerate-node-failures-for-large-jobs", "require-rerunnable-in-preempt-queue"],
),
dict(
    slug="snapshot-processes-before-kill",
    title="Save a process snapshot before PBS kills a job",
    description="PBS execjob_preterm hook that records the job owner's process list on the node just before PBS terminates the job, to help explain walltime kills.",
    event="execjob_preterm", category="node-setup-cleanup",
    summary="When a job is killed at its walltime the user asks what it was doing, and by then the processes are gone. This hook saves a ps listing of the user's processes at the moment PBS is about to terminate the job.",
    how=["Fires when a job is about to be terminated by qdel or a limit.",
         "Runs ps for the job's user and writes the output to SNAPSHOT_DIR/<jobid>.<node>.txt.",
         "Always accepts, so the termination goes ahead."],
    config=[("SNAPSHOT_DIR", "/var/spool/pbs/site/preterm", "Directory for snapshot files (on each node, or shared)."),
            ("PS", "/bin/ps", "Path to ps.")],
    imports="import os;import subprocess",
    body=OWNER + RUN + '''
def main(e):
    job = e.job
    user = _owner(job)
    rc, out = _run([PS, "-u", user, "-o", "pid,ppid,stat,etime,pcpu,rss,args"], 10)
    try:
        if not os.path.isdir(SNAPSHOT_DIR):
            os.makedirs(SNAPSHOT_DIR, 0o750)
        name = "%s.%s.txt" % (job.id, pbs.get_local_nodename())
        with open(os.path.join(SNAPSHOT_DIR, name), "w") as fh:
            fh.write(out if rc == 0 else "ps failed: %s\\n" % out)
    except (IOError, OSError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot save snapshot: %s" % (e.hook_name, exc))
    e.accept()
''',
    tests=[dict(name="snapshot saved", cfg={"SNAPSHOT_DIR": "{tmp}/snap", "PS": "{tmp}/bin/ps"}, stubs={"ps": "echo '  PID  PPID STAT ELAPSED %CPU RSS COMMAND'; echo ' 4242 1 R 10:00 99.0 1024 ./solver'"}, job={"euser": "alice"}, expect="accept", check=["'./solver' in read(tmp + '/snap/123.pbs-server.node001.txt')"]),
           dict(name="ps fails", cfg={"SNAPSHOT_DIR": "{tmp}/snap", "PS": "{tmp}/bin/none"}, job={"euser": "alice"}, expect="accept", check=["'ps failed' in read(tmp + '/snap/123.pbs-server.node001.txt')"]),
           dict(name="dir not writable", cfg={"SNAPSHOT_DIR": "/proc/nope/snap", "PS": "{tmp}/bin/none"}, job={"euser": "alice"}, expect="accept", check=["'cannot save snapshot' in joblog"])],
    caveats=["Snapshots are not cleaned up; add a tmpwatch or cron job for SNAPSHOT_DIR."],
    keywords=["pbs execjob_preterm hook", "pbs job killed walltime diagnose", "pbs what was job doing when killed", "pbs qdel hook"],
    related=["append-usage-summary-to-job-output", "flag-oom-killed-jobs", "kill-stray-user-processes"],
),
]
