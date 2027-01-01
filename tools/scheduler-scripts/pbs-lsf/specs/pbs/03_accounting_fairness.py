LEDGER = '''
def _load_ledger():
    """Return {project: remaining core-hours} from the JSON ledger file."""
    try:
        with open(LEDGER_FILE) as fh:
            return json.load(fh)
    except (IOError, OSError, ValueError):
        return None
'''

SCRIPTS = [
dict(
    slug="require-account-string",
    title="Require an account string on every PBS job",
    description="PBS queuejob hook that rejects jobs submitted without qsub -A, and checks the account string against a format, so every job can be charged.",
    event="queuejob", category="accounting-projects",
    summary="Usage that is not tagged with an account cannot be billed or reported. This hook makes the account string mandatory and checks that it looks like one of yours.",
    how=["Reads Account_Name from the submitted job.",
         "Rejects if it is missing or does not match ACCOUNT_PATTERN.",
         "Skips exempt users and queues."],
    config=[("ACCOUNT_PATTERN", r"^[a-z]+[0-9]{3,6}$", "Regular expression a valid account string must match."),
            ("EXEMPT_QUEUES", ["debug"], "Queues that do not need an account."),
            ("EXEMPT_USERS", ["root"], "Users that do not need an account.")],
    imports="import re",
    body=QN + '''
def main(e):
    job = e.job
    if e.requestor in EXEMPT_USERS or _qname(job) in EXEMPT_QUEUES:
        e.accept()
    acct = str(job.Account_Name) if job.Account_Name else ""
    if not acct:
        e.reject("No account given. Submit with: qsub -A <account> ...")
    if not re.match(ACCOUNT_PATTERN, acct):
        e.reject("Account '%s' is not a valid account string." % acct)
    e.accept()
''',
    tests=[dict(name="valid", job={"Account_Name": "proj123"}, expect="accept"),
           dict(name="missing", job={}, expect="reject", match="qsub -A"),
           dict(name="bad format", job={"Account_Name": "my account"}, expect="reject", match="not a valid"),
           dict(name="debug exempt", job={"queue": "debug"}, expect="accept")],
    keywords=["pbs require account", "pbs qsub -A mandatory", "pbs account_name hook", "pbs job accounting enforce"],
    related=["validate-account-from-file", "require-project", "lock-account-after-submission"],
),
dict(
    slug="validate-account-from-file",
    title="Check PBS account strings against a membership file",
    description="PBS queuejob hook that accepts a job only if the submitter is listed as a member of the account named with qsub -A in a flat file you maintain.",
    event="queuejob", category="accounting-projects",
    summary="A format check does not stop users charging work to someone else's account. This hook checks membership against a file exported from your allocation system, and fills in the account when the user has exactly one.",
    how=["Loads the membership file: one line per account, followed by its users.",
         "If the job names an account, rejects unless the requestor is a member.",
         "If no account is named and the user belongs to exactly one, sets it; otherwise asks the user to choose."],
    config=[("MEMBERSHIP_FILE", "/var/spool/pbs/site/account_members", "Text file: 'account: user1 user2 ...' per line, # for comments."),
            ("FAIL_OPEN", True, "Accept jobs when the file cannot be read (True) or reject them (False).")],
    body='''
def _load():
    table = {}
    with open(MEMBERSHIP_FILE) as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if ":" in line:
                acct, users = line.split(":", 1)
                table[acct.strip()] = set(users.split())
    return table


def main(e):
    job = e.job
    try:
        table = _load()
    except (IOError, OSError):
        if FAIL_OPEN:
            pbs.logmsg(pbs.LOG_WARNING, "%s: cannot read %s" % (e.hook_name, MEMBERSHIP_FILE))
            e.accept()
        e.reject("Account membership data is unavailable; try again later.")
    user = e.requestor
    mine = sorted(a for a, users in table.items() if user in users)
    acct = str(job.Account_Name) if job.Account_Name else ""
    if acct:
        if acct not in mine:
            e.reject("You are not a member of account '%s'. Your accounts: %s"
                     % (acct, ", ".join(mine) or "none"))
        e.accept()
    if len(mine) == 1:
        job.Account_Name = mine[0]
        e.accept()
    if not mine:
        e.reject("You do not belong to any account; contact the administrators.")
    e.reject("You belong to several accounts (%s). Choose one with qsub -A."
             % ", ".join(mine))
''',
    tests=[dict(name="member", files={"{tmp}/m": "proj123: alice bob\nproj456: bob\n"}, cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, job={"Account_Name": "proj123"}, expect="accept"),
           dict(name="not member", files={"{tmp}/m": "proj123: alice bob\nproj456: bob\n"}, cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, job={"Account_Name": "proj456"}, expect="reject", match="proj123"),
           dict(name="auto fill", files={"{tmp}/m": "proj123: alice bob\nproj456: bob\n"}, cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, job={}, expect="accept", check=["str(job.Account_Name) == 'proj123'"]),
           dict(name="ambiguous", requestor="bob", files={"{tmp}/m": "proj123: alice bob\nproj456: bob\n"}, cfg={"MEMBERSHIP_FILE": "{tmp}/m"}, job={}, expect="reject", match="several"),
           dict(name="file missing fail open", cfg={"MEMBERSHIP_FILE": "{tmp}/nope"}, job={"Account_Name": "x"}, expect="accept", check=["'cannot read' in log"])],
    caveats=["The file is read on every submission. Keep it small and on local disk of the server host, and replace it atomically (write then rename)."],
    keywords=["pbs validate account", "pbs account membership hook", "pbs charge wrong account", "pbs allocation account check"],
    related=["require-account-string", "check-allocation-balance", "default-project-from-group"],
),
dict(
    slug="require-project",
    title="Require a project on every PBS job",
    description="PBS queuejob hook that rejects jobs left on the placeholder project and optionally checks qsub -P against a list of known project names.",
    event="queuejob", category="accounting-projects",
    summary="PBS assigns a placeholder project when the user gives none, so fairshare and reports lump that work together. This hook requires a real project and can restrict it to a known list.",
    how=["Reads the job's project attribute.",
         "Rejects when it is empty or equal to the PBS placeholder.",
         "If KNOWN_PROJECTS is not empty, rejects names that are not in it."],
    config=[("KNOWN_PROJECTS", [], "Allowed project names. Leave empty to accept any non-placeholder value."),
            ("PLACEHOLDER", "_pbs_project_default", "Value PBS stores when no project is given."),
            ("EXEMPT_USERS", ["root"], "Users that do not need a project.")],
    body='''
def main(e):
    if e.requestor in EXEMPT_USERS:
        e.accept()
    project = str(e.job.project) if e.job.project else ""
    if not project or project == PLACEHOLDER:
        e.reject("No project given. Submit with: qsub -P <project> ...")
    if KNOWN_PROJECTS and project not in KNOWN_PROJECTS:
        e.reject("Unknown project '%s'." % project)
    e.accept()
''',
    tests=[dict(name="has project", job={"project": "proj123"}, expect="accept"),
           dict(name="placeholder", job={"project": "_pbs_project_default"}, expect="reject", match="qsub -P"),
           dict(name="unknown", cfg={"KNOWN_PROJECTS": ["proj123"]}, job={"project": "other"}, expect="reject", match="Unknown")],
    keywords=["pbs require project", "pbs qsub -P mandatory", "pbs _pbs_project_default", "pbs project fairshare entity"],
    related=["default-project-from-group", "require-account-string", "lock-account-after-submission"],
),
dict(
    slug="check-allocation-balance",
    title="Reject PBS jobs that exceed the project's allocation",
    description="PBS queuejob hook that computes a job's core-hour cost from cores and walltime and rejects it when the project's balance in a ledger file is too low.",
    event="queuejob", category="accounting-projects",
    summary="Without a balance check, a project can queue far more work than it has hours for and only find out at the end of the quarter. This hook compares each job's maximum cost with the remaining balance at submission.",
    how=["Computes cost as total cores times walltime in hours.",
         "Reads the remaining core-hours for the job's account from a JSON ledger file.",
         "Rejects when the cost is above the balance, or when the account has no ledger entry and UNKNOWN_ACCOUNT_OK is False."],
    config=[("LEDGER_FILE", "/var/spool/pbs/site/allocations.json", "JSON object mapping account to remaining core-hours."),
            ("UNKNOWN_ACCOUNT_OK", False, "Accept jobs whose account is not in the ledger."),
            ("FAIL_OPEN", True, "Accept jobs when the ledger cannot be read.")],
    imports="import json",
    body=RL + SEL + TOT + LEDGER + '''
def main(e):
    job = e.job
    acct = str(job.Account_Name) if job.Account_Name else ""
    wt = _rl(job, "walltime")
    if not acct or wt is None:
        e.accept()  # other hooks require these; nothing to price here
    ledger = _load_ledger()
    if ledger is None:
        if FAIL_OPEN:
            e.accept()
        e.reject("Allocation data is unavailable; try again later.")
    if acct not in ledger:
        if UNKNOWN_ACCOUNT_OK:
            e.accept()
        e.reject("Account '%s' has no allocation." % acct)
    cost = (_total(job, "ncpus", 1) or 1) * int(wt) / 3600.0
    left = float(ledger[acct])
    if cost > left:
        e.reject("This job could use %.0f core-hours but account '%s' has %.0f "
                 "left. Request less time or fewer cores." % (cost, acct, left))
    e.accept()
''',
    tests=[dict(name="enough", files={"{tmp}/l.json": '{"proj123": 1000}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"Account_Name": "proj123", "Resource_List": {"select": "2:ncpus=16", "walltime": "10:00:00"}}, expect="accept"),
           dict(name="too expensive", files={"{tmp}/l.json": '{"proj123": 100}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"Account_Name": "proj123", "Resource_List": {"select": "2:ncpus=16", "walltime": "10:00:00"}}, expect="reject", match="320 core-hours"),
           dict(name="unknown account", files={"{tmp}/l.json": '{}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"Account_Name": "zzz", "Resource_List": {"walltime": "1:00:00"}}, expect="reject", match="no allocation"),
           dict(name="ledger missing", cfg={"LEDGER_FILE": "{tmp}/none.json"}, job={"Account_Name": "proj123", "Resource_List": {"walltime": "1:00:00"}}, expect="accept")],
    caveats=["The check prices each job on its own; many queued jobs can together exceed the balance. Pair it with the run-time hold hook.",
             "Something must keep the ledger current: the jobobit ledger hook in this collection, or an export from your allocation database."],
    keywords=["pbs allocation check", "pbs core hours balance hook", "pbs reject job no allocation", "pbs project budget"],
    related=["hold-job-when-allocation-exhausted", "update-allocation-ledger", "validate-account-from-file"],
),
dict(
    slug="hold-job-when-allocation-exhausted",
    title="Hold PBS jobs at run time when the allocation is spent",
    description="PBS runjob hook that checks the account's remaining core-hours just before a job starts and places a system hold on it if the balance is gone.",
    event="runjob", category="accounting-projects", fail="open",
    summary="A balance check at submission is stale by the time a job reaches the front of the queue. This hook repeats the check at the moment the scheduler tries to run the job and holds it instead of letting it start.",
    how=["Reads the job's account, total cores and walltime.",
         "Compares the cost with the account's balance in the JSON ledger.",
         "If the balance is too low, sets a system hold on the job and rejects the run request so the scheduler moves on."],
    config=[("LEDGER_FILE", "/var/spool/pbs/site/allocations.json", "JSON object mapping account to remaining core-hours."),
            ("MIN_BALANCE", 0.0, "Jobs may start while the balance after the job stays above this value.")],
    imports="import json",
    body=RL + SEL + TOT + LEDGER + '''
def main(e):
    job = e.job
    acct = str(job.Account_Name) if job.Account_Name else ""
    wt = _rl(job, "walltime")
    ledger = _load_ledger()
    if not acct or wt is None or ledger is None or acct not in ledger:
        e.accept()
    cost = (_total(job, "ncpus", 1) or 1) * int(wt) / 3600.0
    if float(ledger[acct]) - cost < MIN_BALANCE:
        # A hold keeps the scheduler from retrying this job every cycle.
        job.Hold_Types = pbs.hold_types("s")
        e.reject("account %s has %.0f core-hours left, job needs up to %.0f; "
                 "job held" % (acct, float(ledger[acct]), cost))
    e.accept()
''',
    tests=[dict(name="runs", files={"{tmp}/l.json": '{"proj123": 5000}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"Account_Name": "proj123", "Resource_List": {"ncpus": 32, "walltime": "10:00:00"}}, expect="accept"),
           dict(name="held", files={"{tmp}/l.json": '{"proj123": 50}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"Account_Name": "proj123", "Resource_List": {"ncpus": 32, "walltime": "10:00:00"}}, expect="reject", match="held", check=["str(job.Hold_Types) == 's'"]),
           dict(name="no ledger entry", files={"{tmp}/l.json": '{}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"Account_Name": "proj123", "Resource_List": {"walltime": "1:00:00"}}, expect="accept")],
    caveats=["Held jobs need someone to release them (qrls -h s) once the allocation is topped up; nothing here does that automatically.",
             "A runjob hook adds work to every job start. Keep the ledger on local disk."],
    keywords=["pbs runjob hook hold", "pbs allocation exhausted hold job", "pbs system hold hook", "pbs stop jobs over budget"],
    related=["check-allocation-balance", "update-allocation-ledger", "hold-jobs-crossing-maintenance"],
),
dict(
    slug="update-allocation-ledger",
    title="Deduct used core-hours from a ledger when PBS jobs end",
    description="PBS jobobit hook that subtracts each finished job's core-hours from its account's balance in a JSON ledger used by the allocation check hooks.",
    event="jobobit", category="accounting-projects",
    summary="Balance checks are only as good as the balance they read. This hook keeps a simple ledger current by charging each job for the cores it held and the time it actually ran.",
    how=["Reads the ended job's account, cores and used walltime.",
         "Loads the ledger, subtracts cores times hours from the account's balance, and writes it back through a temporary file and rename.",
         "Logs the charge to the server log; accounts not in the ledger are left alone."],
    config=[("LEDGER_FILE", "/var/spool/pbs/site/allocations.json", "JSON object mapping account to remaining core-hours."),
            ("CHARGE_FAILED_JOBS", True, "Charge jobs that ended with a non-zero exit status.")],
    imports="import json;import os",
    body=RL + '''
def _ru(job, name):
    try:
        return job.resources_used[name]
    except Exception:
        return None


def main(e):
    job = e.job
    acct = str(job.Account_Name) if job.Account_Name else ""
    used = _ru(job, "walltime")
    if not acct or used is None:
        e.accept()
    if not CHARGE_FAILED_JOBS and job.Exit_status not in (None, 0):
        e.accept()
    try:
        with open(LEDGER_FILE) as fh:
            ledger = json.load(fh)
    except (IOError, OSError, ValueError):
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot read %s" % (e.hook_name, LEDGER_FILE))
        e.accept()
    if acct not in ledger:
        e.accept()
    ncpus = _rl(job, "ncpus") or _ru(job, "ncpus") or 1
    charge = int(ncpus) * int(used) / 3600.0
    ledger[acct] = round(float(ledger[acct]) - charge, 3)
    tmp = LEDGER_FILE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(ledger, fh, indent=1, sort_keys=True)
    os.rename(tmp, LEDGER_FILE)
    pbs.logmsg(pbs.LOG_DEBUG, "%s: charged %.2f core-hours to %s for %s"
               % (e.hook_name, charge, acct, job.id))
    e.accept()
''',
    tests=[dict(name="charged", files={"{tmp}/l.json": '{"proj123": 100}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"Account_Name": "proj123", "Exit_status": 0, "Resource_List": {"ncpus": 8}, "resources_used": {"walltime": "02:00:00"}}, expect="accept", check=["'84.0' in read(tmp + '/l.json')", "'charged 16.00' in log"]),
           dict(name="no account", files={"{tmp}/l.json": '{"proj123": 100}'}, cfg={"LEDGER_FILE": "{tmp}/l.json"}, job={"resources_used": {"walltime": "02:00:00"}}, expect="accept", check=["'100' in read(tmp + '/l.json')", "log == ''"]),
           dict(name="ledger unreadable", cfg={"LEDGER_FILE": "{tmp}/x.json"}, job={"Account_Name": "proj123", "resources_used": {"walltime": "02:00:00"}}, expect="accept", check=["'cannot read' in log"])],
    caveats=["The jobobit event exists in current OpenPBS but not in older PBS Professional releases; check `qmgr -c 'list hook'` event names on your version.",
             "Treat the ledger as a convenience, not as the system of record: rebuild it from the accounting logs periodically."],
    keywords=["pbs jobobit hook", "pbs charge core hours", "pbs allocation ledger", "pbs end of job accounting hook"],
    related=["check-allocation-balance", "hold-job-when-allocation-exhausted", "write-job-end-record"],
),
dict(
    slug="lock-account-after-submission",
    title="Lock the PBS account and project after submission",
    description="PBS modifyjob hook that stops users changing Account_Name or project with qalter once a job is queued, so charges cannot be moved after the fact.",
    event="modifyjob", category="accounting-projects",
    summary="Checks on the account at submission mean little if qalter -A can swap it afterwards. This hook freezes the charging attributes for everyone except operators.",
    how=["Ignores requests from the server, scheduler, MoM and listed operators.",
         "Looks at whether the qalter request touches Account_Name or project.",
         "Rejects the request when the new value differs from the job's current one."],
    config=[("OPERATORS", ["root"], "Users allowed to change the account or project."),
            ("LOCKED", ["Account_Name", "project"], "Attributes that cannot be changed after submission.")],
    body=SYSREQ + '''
def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    for attr in LOCKED:
        new = getattr(e.job, attr)
        if new is None or str(new) == "":
            continue
        old = getattr(e.job_o, attr)
        if str(new) != str(old if old is not None else ""):
            e.reject("%s cannot be changed after submission (%s -> %s). Delete "
                     "and resubmit the job." % (attr, old, new))
    e.accept()
''',
    tests=[dict(name="unrelated change", job={"Job_Name": "x"}, job_o={"Account_Name": "proj123"}, expect="accept"),
           dict(name="account change", job={"Account_Name": "proj999"}, job_o={"Account_Name": "proj123"}, expect="reject", match="Account_Name"),
           dict(name="project change", job={"project": "b"}, job_o={"project": "a"}, expect="reject", match="project"),
           dict(name="operator", requestor="root", job={"Account_Name": "proj999"}, job_o={"Account_Name": "proj123"}, expect="accept")],
    keywords=["pbs qalter account", "pbs lock job attributes", "pbs modifyjob hook", "pbs change project after submit"],
    related=["require-account-string", "restrict-qalter-walltime-increase", "audit-qalter-changes"],
),
# ------------------------------------------------------------ fairness
dict(
    slug="cap-user-priority",
    title="Cap the priority users can give their own PBS jobs",
    description="PBS queuejob and modifyjob hook that clamps or rejects qsub -p values above a ceiling for ordinary users, so job priority cannot be self-awarded.",
    event="queuejob,modifyjob", category="priority-fairness",
    summary="If the job sort formula includes job priority, any user can jump the queue with qsub -p 1023. This hook keeps user-set priority at or below a ceiling while operators can still raise it.",
    how=["Reads the Priority attribute from the submission or qalter request.",
         "Leaves values at or below MAX_USER_PRIORITY alone.",
         "Clamps higher values to the ceiling, or rejects them when REJECT is True."],
    config=[("MAX_USER_PRIORITY", 0, "Highest Priority a normal user may set (range is -1024 to 1023)."),
            ("REJECT", False, "Reject instead of clamping."),
            ("OPERATORS", ["root"], "Users who may set any priority.")],
    body=SYSREQ + '''
def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    job = e.job
    if job.Priority is None or str(job.Priority) == "":
        e.accept()
    if int(str(job.Priority)) > MAX_USER_PRIORITY:
        if REJECT:
            e.reject("Priority above %d is reserved for operators." % MAX_USER_PRIORITY)
        job.Priority = MAX_USER_PRIORITY
    e.accept()
''',
    tests=[dict(name="no priority", job={}, expect="accept"),
           dict(name="low ok", job={"Priority": -10}, expect="accept", check=["int(job.Priority) == -10"]),
           dict(name="clamped", job={"Priority": 1000}, expect="accept", check=["int(job.Priority) == 0"]),
           dict(name="rejected", cfg={"REJECT": True}, job={"Priority": 1000}, expect="reject", match="reserved"),
           dict(name="qalter clamped", event="modifyjob", job={"Priority": 500}, expect="accept", check=["int(job.Priority) == 0"])],
    keywords=["pbs qsub -p priority limit", "pbs job_priority abuse", "pbs cap priority hook", "pbs job sort formula priority"],
    related=["set-preempt-targets-for-urgent-queue", "limit-queued-core-hours-per-user", "restrict-qalter-walltime-increase"],
),
dict(
    slug="limit-queued-core-hours-per-user",
    title="Limit the core-hours one user can have queued in PBS",
    description="PBS queuejob hook that sums cores times walltime over a user's queued jobs and rejects new submissions once the total passes a ceiling.",
    event="queuejob", category="priority-fairness",
    summary="Job-count limits treat a one-core test and a thousand-core week the same. This hook limits the queued work itself, which is what distorts start-time estimates and fairshare.",
    how=["Prices the new job as total cores times walltime hours.",
         "Walks the server's job list and adds up the same product for the user's jobs that are queued or held.",
         "Rejects the new job if the sum would exceed MAX_QUEUED_CORE_HOURS."],
    config=[("MAX_QUEUED_CORE_HOURS", 500000, "Most queued core-hours per user, including the job being submitted."),
            ("ASSUMED_WALLTIME_HOURS", 24, "Hours to assume for jobs without a walltime."),
            ("EXEMPT_USERS", ["root"], "Users not subject to the limit.")],
    body=RL + SEL + TOT + '''
def _cost(job):
    wt = _rl(job, "walltime")
    hours = int(wt) / 3600.0 if wt is not None else ASSUMED_WALLTIME_HOURS
    return (_total(job, "ncpus", 1) or 1) * hours


def main(e):
    user = e.requestor
    if user in EXEMPT_USERS:
        e.accept()
    total = _cost(e.job)
    for other in pbs.server().jobs():
        if str(other.Job_Owner or "").split("@")[0] != user:
            continue
        if other.job_state in (pbs.JOB_STATE_QUEUED, pbs.JOB_STATE_HELD,
                               pbs.JOB_STATE_WAITING):
            total += _cost(other)
    if total > MAX_QUEUED_CORE_HOURS:
        e.reject("You would have %.0f core-hours queued; the limit is %d. Wait "
                 "for some jobs to start." % (total, MAX_QUEUED_CORE_HOURS))
    e.accept()
''',
    tests=[dict(name="under", job={"Resource_List": {"select": "1:ncpus=8", "walltime": "10:00:00"}}, expect="accept"),
           dict(name="over with queue", cfg={"MAX_QUEUED_CORE_HOURS": 1000}, job={"Resource_List": {"select": "1:ncpus=8", "walltime": "10:00:00"}},
                server={"jobs": [{"id": "1.s", "Job_Owner": "alice@login001", "job_state": "Q", "Resource_List": {"ncpus": 100, "walltime": "10:00:00"}},
                                 {"id": "2.s", "Job_Owner": "bob@login001", "job_state": "Q", "Resource_List": {"ncpus": 9999, "walltime": "10:00:00"}}]},
                expect="reject", match="1080 core-hours"),
           dict(name="running not counted", cfg={"MAX_QUEUED_CORE_HOURS": 1000}, job={"Resource_List": {"select": "1:ncpus=8", "walltime": "10:00:00"}},
                server={"jobs": [{"id": "1.s", "Job_Owner": "alice@login001", "job_state": "R", "Resource_List": {"ncpus": 100, "walltime": "10:00:00"}}]}, expect="accept")],
    caveats=["The hook walks every job on the server at each submission. On servers with tens of thousands of jobs, measure the cost and raise the hook alarm.",
             "Array jobs are priced as one job of their subjob size."],
    keywords=["pbs limit queued jobs per user", "pbs queued core hours limit", "pbs max_queued alternative", "pbs user floods queue"],
    related=["throttle-submission-rate", "cap-total-cores-per-job", "reject-duplicate-queued-jobs"],
),
dict(
    slug="throttle-submission-rate",
    title="Throttle PBS job submissions per user per minute",
    description="PBS queuejob hook that counts each user's recent submissions in a small state file and rejects qsub calls above a per-minute rate.",
    event="queuejob", category="priority-fairness",
    summary="A shell loop that calls qsub thousands of times can make the server unresponsive for everyone. This hook rate-limits submissions per user and points the user at job arrays.",
    how=["Keeps one state file per user holding the timestamps of recent submissions.",
         "Drops timestamps older than WINDOW_SECONDS and counts the rest.",
         "Rejects when the count has reached MAX_PER_WINDOW; otherwise records this submission."],
    config=[("MAX_PER_WINDOW", 60, "Submissions allowed per user per window."),
            ("WINDOW_SECONDS", 60, "Length of the window."),
            ("STATE_DIR", "/var/spool/pbs/site/submit_rate", "Directory for per-user state files (created if missing, on the server host)."),
            ("EXEMPT_USERS", ["root"], "Users not subject to the limit.")],
    imports="import os;import re;import time",
    body='''
def main(e):
    user = e.requestor
    if user in EXEMPT_USERS or not re.match(r"^[A-Za-z0-9_.-]+$", user):
        e.accept()
    now = time.time()
    if not os.path.isdir(STATE_DIR):
        os.makedirs(STATE_DIR, 0o700)
    path = os.path.join(STATE_DIR, user)
    stamps = []
    try:
        with open(path) as fh:
            stamps = [float(x) for x in fh.read().split()]
    except (IOError, OSError, ValueError):
        pass
    stamps = [t for t in stamps if now - t < WINDOW_SECONDS]
    if len(stamps) >= MAX_PER_WINDOW:
        e.reject("Too many submissions: %d in the last %d seconds. Use a job "
                 "array (qsub -J) for many similar jobs."
                 % (len(stamps), WINDOW_SECONDS))
    stamps.append(now)
    with open(path, "w") as fh:
        fh.write(" ".join("%.1f" % t for t in stamps))
    e.accept()
''',
    tests=[dict(name="first submission", cfg={"STATE_DIR": "{tmp}/rate"}, now=1000000, job={}, expect="accept", check=["read(tmp + '/rate/alice').strip() == '1000000.0'"]),
           dict(name="over limit", cfg={"STATE_DIR": "{tmp}/rate", "MAX_PER_WINDOW": 3}, now=1000000, files={"{tmp}/rate/alice": "999990.0 999995.0 999999.0"}, job={}, expect="reject", match="job array"),
           dict(name="old stamps expire", cfg={"STATE_DIR": "{tmp}/rate", "MAX_PER_WINDOW": 3}, now=1000000, files={"{tmp}/rate/alice": "900000.0 900001.0 900002.0"}, job={}, expect="accept", check=["read(tmp + '/rate/alice').strip() == '1000000.0'"])],
    caveats=["Each submission does a small read and write on the server host's disk. Put STATE_DIR on local storage, not NFS."],
    keywords=["pbs qsub loop overload", "pbs submission rate limit", "pbs throttle qsub", "pbs server slow many submissions"],
    related=["limit-queued-core-hours-per-user", "cap-array-size", "reject-duplicate-queued-jobs"],
),
dict(
    slug="reject-duplicate-queued-jobs",
    title="Reject accidental duplicate PBS submissions",
    description="PBS queuejob hook that rejects a job when the same user already has a queued job with the same name, queue and resource request, catching double submits.",
    event="queuejob", category="priority-fairness",
    summary="A script run twice or a retry loop without a check leaves pairs of identical jobs that waste allocation and overwrite each other's output. This hook spots exact repeats while the first copy is still queued.",
    how=["Builds a signature from the job name, queue, select statement and walltime.",
         "Compares it with the signature of each queued job the user already has.",
         "Rejects on a match unless the job name is on the ignore list or the job is an array."],
    config=[("IGNORE_NAMES", ["STDIN"], "Job names that are never treated as duplicates."),
            ("EXEMPT_USERS", ["root"], "Users not subject to the check.")],
    body=RL + '''
def _sig(job):
    queue = str(job.queue) if job.queue else ""
    return (str(job.Job_Name or ""), queue, str(_rl(job, "select") or ""),
            str(_rl(job, "ncpus") or ""), int(_rl(job, "walltime") or 0))


def main(e):
    job = e.job
    name = str(job.Job_Name or "")
    if e.requestor in EXEMPT_USERS or not name or name in IGNORE_NAMES:
        e.accept()
    if job.array_indices_submitted:
        e.accept()
    mine = _sig(job)
    for other in pbs.server().jobs():
        if str(other.Job_Owner or "").split("@")[0] != e.requestor:
            continue
        if other.job_state != pbs.JOB_STATE_QUEUED:
            continue
        theirs = _sig(other)
        # a job submitted without -q shows its assigned queue once queued
        if theirs[0] == mine[0] and theirs[2:] == mine[2:] and \\
                (not mine[1] or mine[1] == theirs[1]):
            e.reject("An identical job named '%s' is already queued (%s). "
                     "Delete it first or change the job name."
                     % (name, other.id))
    e.accept()
''',
    tests=[dict(name="no twin", job={"Job_Name": "run1", "Resource_List": {"select": "1:ncpus=4", "walltime": "1:00:00"}}, expect="accept"),
           dict(name="twin queued", job={"Job_Name": "run1", "Resource_List": {"select": "1:ncpus=4", "walltime": "1:00:00"}},
                server={"jobs": [{"id": "7.s", "Job_Owner": "alice@login001", "job_state": "Q", "queue": "workq", "Job_Name": "run1", "Resource_List": {"select": "1:ncpus=4", "walltime": "01:00:00"}}]}, expect="reject", match="7.s"),
           dict(name="twin running is fine", job={"Job_Name": "run1", "Resource_List": {"select": "1:ncpus=4", "walltime": "1:00:00"}},
                server={"jobs": [{"id": "7.s", "Job_Owner": "alice@login001", "job_state": "R", "queue": "workq", "Job_Name": "run1", "Resource_List": {"select": "1:ncpus=4", "walltime": "01:00:00"}}]}, expect="accept"),
           dict(name="STDIN ignored", job={"Job_Name": "STDIN"}, server={"jobs": [{"id": "7.s", "Job_Owner": "alice@login001", "job_state": "Q", "Job_Name": "STDIN"}]}, expect="accept")],
    caveats=["Parameter sweeps that reuse one job name and differ only in environment variables look identical; tell users to vary the name or use arrays.",
             "Walks the server's job list on every submission."],
    keywords=["pbs duplicate job submission", "pbs double submit guard", "pbs same job queued twice", "pbs hook server jobs iterate"],
    related=["throttle-submission-rate", "limit-queued-core-hours-per-user", "sanitize-job-name"],
),
dict(
    slug="block-suspended-users",
    title="Block PBS submissions from suspended users",
    description="PBS queuejob hook that rejects jobs from users listed in a suspension file, showing each user the reason and contact given for their entry.",
    event="queuejob", category="priority-fairness",
    summary="When an account is suspended for policy or security reasons the user should get a clear message, not a silent ACL denial. This hook reads a small file of suspended users and their reasons.",
    how=["Reads the suspension file: user name, optional expiry date, then a free-text reason.",
         "Ignores entries whose expiry date has passed.",
         "Rejects submissions from listed users with the reason from the file."],
    config=[("SUSPEND_FILE", "/var/spool/pbs/site/suspended_users", "Lines of 'user YYYY-MM-DD|- reason text'. '-' means no expiry."),
            ("CONTACT", "the administrators", "Who the user should contact, shown in the message.")],
    imports="import time",
    body='''
def main(e):
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    try:
        fh = open(SUSPEND_FILE)
    except (IOError, OSError):
        e.accept()  # no file means nobody is suspended
    with fh:
        for line in fh:
            parts = line.split(None, 2)
            if len(parts) < 2 or parts[0].startswith("#"):
                continue
            user, until = parts[0], parts[1]
            reason = parts[2].strip() if len(parts) > 2 else "no reason recorded"
            if user != e.requestor:
                continue
            if until != "-" and until < today:
                continue
            e.reject("Your account is suspended from submitting jobs: %s. "
                     "Contact %s." % (reason, CONTACT))
    e.accept()
''',
    tests=[dict(name="no file", cfg={"SUSPEND_FILE": "{tmp}/none"}, job={}, expect="accept"),
           dict(name="suspended", cfg={"SUSPEND_FILE": "{tmp}/s"}, files={"{tmp}/s": "# user until reason\nalice - running jobs on login nodes\n"}, job={}, expect="reject", match="login nodes"),
           dict(name="expired", now=1800000000, cfg={"SUSPEND_FILE": "{tmp}/s"}, files={"{tmp}/s": "alice 2020-01-01 old issue\n"}, job={}, expect="accept"),
           dict(name="someone else", cfg={"SUSPEND_FILE": "{tmp}/s"}, files={"{tmp}/s": "bob - reason\n"}, job={}, expect="accept")],
    caveats=["This stops new submissions only. Jobs already queued or running are untouched; use qhold or qdel for those."],
    keywords=["pbs block user", "pbs suspend user submissions", "pbs acl_users deny message", "pbs ban user hook"],
    related=["block-system-users", "submission-freeze-switch", "restrict-submit-hosts"],
),
dict(
    slug="defer-large-jobs-to-off-hours",
    title="Start large PBS jobs only outside business hours",
    description="PBS runjob hook that refuses to start jobs above a core count during weekday working hours and sets their start time to the evening instead.",
    event="runjob", category="priority-fairness",
    summary="Draining nodes for one huge job during the day leaves the cluster idle just when interactive and short work is busiest. This hook lets the scheduler start big jobs only at night and on weekends.",
    how=["Accepts every job at or below BIG_JOB_CORES and every job outside the busy window.",
         "For a large job inside the window, sets Execution_Time to the end of the window.",
         "Rejects the run request, so the job waits until that time without being retried each cycle."],
    config=[("BIG_JOB_CORES", 2048, "Jobs with more cores than this are deferred."),
            ("BUSY_START_HOUR", 8, "Start of the busy window, local time, 24h."),
            ("BUSY_END_HOUR", 18, "End of the busy window."),
            ("BUSY_WEEKDAYS", [0, 1, 2, 3, 4], "Days the window applies to, Monday=0."),
            ("EXEMPT_QUEUES", ["priority"], "Queues that are never deferred.")],
    imports="import time",
    body=RL + SEL + TOT + '''
def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES or _total(job, "ncpus", 1) <= BIG_JOB_CORES:
        e.accept()
    now = time.time()
    lt = time.localtime(now)
    if lt.tm_wday not in BUSY_WEEKDAYS or \\
            not BUSY_START_HOUR <= lt.tm_hour < BUSY_END_HOUR:
        e.accept()
    start = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, BUSY_END_HOUR,
                         0, 0, 0, 0, -1))
    job.Execution_Time = int(start)
    e.reject("large job deferred until %02d:00 (more than %d cores during "
             "business hours)" % (BUSY_END_HOUR, BIG_JOB_CORES))
''',
    tests=[dict(name="small job daytime", now=1800273600, job={"Resource_List": {"ncpus": 64}}, expect="accept"),
           dict(name="big job daytime", now=1800273600, job={"Resource_List": {"ncpus": 4096}}, expect="reject", match="deferred", check=["int(job.Execution_Time) == 1800295200"]),
           dict(name="big job night", now=1800313200, job={"Resource_List": {"ncpus": 4096}}, expect="accept"),
           dict(name="priority queue", now=1800273600, job={"queue": "priority", "Resource_List": {"ncpus": 4096}}, expect="accept")],
    caveats=["The hook uses the server host's local time zone.",
             "The scheduler has already chosen nodes when runjob fires; a rejected run costs that cycle's work for this job."],
    keywords=["pbs run large jobs at night", "pbs runjob hook execution_time", "pbs defer job start", "pbs business hours policy"],
    related=["hold-jobs-crossing-maintenance", "cap-total-cores-per-job", "cap-deferred-start-time"],
),
dict(
    slug="set-preempt-targets-for-urgent-queue",
    title="Limit which PBS jobs an urgent queue may preempt",
    description="PBS queuejob hook that sets Resource_List.preempt_targets on jobs in an urgent queue, so they preempt only scavenger-queue work and nothing else.",
    event="queuejob", category="priority-fairness",
    summary="By default a high-priority job may preempt any lower-priority job, including long production runs. Setting preempt_targets per job restricts the victims to queues that were designed to be interrupted.",
    how=["Applies to jobs submitted to queues in the TARGETS table.",
         "Sets Resource_List.preempt_targets to the configured list for that queue.",
         "Removes any preempt_targets a user tried to set elsewhere when STRIP_ELSEWHERE is True."],
    config=[("TARGETS", {"urgent": "queue=scavenger,queue=low"}, "preempt_targets value per submission queue."),
            ("STRIP_ELSEWHERE", True, "Reject user-supplied preempt_targets in other queues.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    queue = _qname(job)
    if queue in TARGETS:
        job.Resource_List["preempt_targets"] = TARGETS[queue]
        e.accept()
    if STRIP_ELSEWHERE and _rl(job, "preempt_targets") is not None:
        e.reject("preempt_targets can only be used in queue(s): %s"
                 % ", ".join(sorted(TARGETS)))
    e.accept()
''',
    tests=[dict(name="urgent", job={"queue": "urgent"}, expect="accept", check=["job.Resource_List['preempt_targets'] == 'queue=scavenger,queue=low'"]),
           dict(name="normal", job={"queue": "workq"}, expect="accept", check=["job.Resource_List['preempt_targets'] is None"]),
           dict(name="user tries", job={"queue": "workq", "Resource_List": {"preempt_targets": "queue=workq"}}, expect="reject", match="urgent")],
    caveats=["Preemption itself is configured in the scheduler (preemptive_sched, preempt_prio, preempt_order); this hook only narrows the targets."],
    keywords=["pbs preempt_targets", "pbs urgent queue preemption", "pbs limit preemption victims", "pbs scavenger queue preempt"],
    related=["require-rerunnable-in-preempt-queue", "cap-user-priority", "defer-large-jobs-to-off-hours"],
),
]
