SCRIPTS = [
dict(
    slug="require-walltime",
    title="Require a walltime on every PBS job",
    description="PBS queuejob hook that rejects any job submitted without a walltime request, so the scheduler can backfill and plan reservations accurately.",
    event="queuejob", category="submission-validation",
    summary="Jobs without a walltime get the queue or server default, which is usually far too long and defeats backfill. This hook makes users state how long the job needs.",
    how=["Reads Resource_List.walltime from the job being submitted.",
         "Accepts the job if a walltime is present or the queue is listed as exempt.",
         "Otherwise rejects it with a message showing the qsub syntax to use."],
    config=[("EXEMPT_QUEUES", ["interactive"], "Queues where a missing walltime is allowed (they should have resources_default.walltime set)."),
            ("EXEMPT_USERS", ["root"], "Users that are never rejected.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    if e.requestor in EXEMPT_USERS or _qname(job) in EXEMPT_QUEUES:
        e.accept()
    if _rl(job, "walltime") is None:
        e.reject("No walltime requested. Add one, for example: "
                 "qsub -l walltime=02:00:00 ...")
    e.accept()
''',
    tests=[dict(name="has walltime", job={"Resource_List": {"walltime": "01:00:00"}}, expect="accept"),
           dict(name="missing", job={}, expect="reject", match="walltime"),
           dict(name="exempt queue", job={"queue": "interactive"}, expect="accept")],
    caveats=["Jobs routed later into an exempt queue are still checked against the queue named at submission."],
    keywords=["pbs require walltime", "pbs hook reject job without walltime", "qsub walltime mandatory", "openpbs queuejob hook example"],
    related=["cap-walltime-by-queue", "default-walltime-by-queue", "reject-short-walltime-jobs"],
),
dict(
    slug="cap-walltime-by-queue",
    title="Cap PBS job walltime per queue",
    description="PBS queuejob hook that rejects jobs asking for more walltime than a per-queue limit, with a clear message naming the limit and the queue.",
    event="queuejob", category="submission-validation",
    summary="The built-in resources_max.walltime check gives users a terse error and no hint about which queue would accept the job. This hook enforces the same kind of cap with a readable message and a table you keep in one place.",
    how=["Looks up the submission queue in the MAX_WALLTIME table, falling back to the DEFAULT entry.",
         "Compares the requested walltime in seconds against the limit.",
         "Rejects with the limit and the longest-running queue named, or accepts."],
    config=[("MAX_WALLTIME", {"debug": "00:30:00", "workq": "48:00:00", "long": "168:00:00"}, "Longest walltime allowed per queue, as HH:MM:SS."),
            ("DEFAULT_MAX", "48:00:00", "Limit for queues not listed, including jobs submitted without -q."),
            ("EXEMPT_USERS", ["root"], "Users that are never rejected.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    wt = _rl(job, "walltime")
    if wt is None or e.requestor in EXEMPT_USERS:
        e.accept()
    queue = _qname(job)
    limit = pbs.duration(MAX_WALLTIME.get(queue, DEFAULT_MAX))
    if int(wt) > int(limit):
        longest = max(MAX_WALLTIME, key=lambda q: int(pbs.duration(MAX_WALLTIME[q])))
        e.reject("walltime %s exceeds the %s limit for queue '%s'. The longest "
                 "queue is '%s' (%s)." % (wt, limit, queue or "default", longest,
                                          MAX_WALLTIME[longest]))
    e.accept()
''',
    tests=[dict(name="within", job={"queue": "debug", "Resource_List": {"walltime": "00:20:00"}}, expect="accept"),
           dict(name="over", job={"queue": "debug", "Resource_List": {"walltime": "02:00:00"}}, expect="reject", match="long"),
           dict(name="default limit", job={"Resource_List": {"walltime": "72:00:00"}}, expect="reject", match="default")],
    caveats=["Keep resources_max.walltime on the queues as well: qalter and qmove do not pass through a queuejob hook."],
    keywords=["pbs max walltime per queue", "pbs hook walltime limit", "resources_max.walltime message", "openpbs cap walltime"],
    related=["require-walltime", "route-by-walltime", "restrict-qalter-walltime-increase"],
),
dict(
    slug="reject-short-walltime-jobs",
    title="Reject very short PBS jobs outside the debug queue",
    description="PBS queuejob hook that rejects jobs with a walltime under a minimum outside listed queues, to stop floods of tiny jobs that thrash the scheduler.",
    event="queuejob", category="submission-validation",
    summary="Thousands of one-minute jobs cost more in scheduling and node setup than they do in compute. This hook pushes that work into job arrays or a task farm by refusing tiny walltimes outside queues meant for them.",
    how=["Skips queues listed in SHORT_OK_QUEUES and jobs with no walltime.",
         "Rejects when the requested walltime is below MIN_WALLTIME_SECONDS.",
         "The message tells the user to batch the work or use the debug queue."],
    config=[("MIN_WALLTIME_SECONDS", 300, "Smallest walltime accepted outside the exempt queues."),
            ("SHORT_OK_QUEUES", ["debug", "interactive"], "Queues where short jobs are fine.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    wt = _rl(job, "walltime")
    if wt is None or _qname(job) in SHORT_OK_QUEUES:
        e.accept()
    if int(wt) < MIN_WALLTIME_SECONDS:
        e.reject("walltime %s is shorter than the %d second minimum. Group short "
                 "tasks into one job or a job array, or use queue %s."
                 % (wt, MIN_WALLTIME_SECONDS, SHORT_OK_QUEUES[0]))
    e.accept()
''',
    tests=[dict(name="long enough", job={"Resource_List": {"walltime": "00:10:00"}}, expect="accept"),
           dict(name="too short", job={"Resource_List": {"walltime": "00:01:00"}}, expect="reject", match="minimum"),
           dict(name="debug ok", job={"queue": "debug", "Resource_List": {"walltime": "60"}}, expect="accept")],
    caveats=["A user can pad the walltime to get past the check; pair it with accounting reports on actual run time."],
    keywords=["pbs minimum walltime", "pbs reject short jobs", "too many small jobs pbs", "pbs scheduler overload short jobs"],
    related=["require-walltime", "throttle-submission-rate", "cap-array-size"],
),
dict(
    slug="require-memory-request",
    title="Require a memory request on every PBS job",
    description="PBS queuejob hook that rejects jobs with no mem request in either the select statement or the job-wide resource list, preventing memory overcommit.",
    event="queuejob", category="submission-validation",
    summary="A job with no memory request is scheduled as if it needs none, so several can land on one node and push it into swap or the OOM killer. This hook makes the request mandatory.",
    how=["Parses the select statement and checks every chunk for a mem value.",
         "Falls back to the job-wide Resource_List.mem for old-style submissions.",
         "Rejects when neither is present, unless the queue is exempt."],
    config=[("EXEMPT_QUEUES", [], "Queues where a missing memory request is allowed."),
            ("REQUIRE_IN_EVERY_CHUNK", True, "If True, every chunk of a multi-chunk select must carry its own mem value.")],
    body=RL + QN + SEL + '''
def main(e):
    job = e.job
    if _qname(job) in EXEMPT_QUEUES:
        e.accept()
    chunks = _chunks(job)
    if chunks:
        have = ["mem" in r for _, r in chunks]
        ok = all(have) if REQUIRE_IN_EVERY_CHUNK else any(have)
    else:
        ok = _rl(job, "mem") is not None
    if not ok:
        e.reject("No memory requested. Add mem to each chunk, for example: "
                 "qsub -l select=1:ncpus=4:mem=16gb ...")
    e.accept()
''',
    tests=[dict(name="select with mem", job={"Resource_List": {"select": "2:ncpus=4:mem=8gb"}}, expect="accept"),
           dict(name="select without mem", job={"Resource_List": {"select": "2:ncpus=4"}}, expect="reject", match="mem"),
           dict(name="one chunk missing", job={"Resource_List": {"select": "1:ncpus=4:mem=8gb+1:ncpus=2"}}, expect="reject"),
           dict(name="old style", job={"Resource_List": {"ncpus": 4, "mem": "4gb"}}, expect="accept")],
    caveats=["If the server sets default_chunk.mem the scheduler already has a value; decide whether you want a default or a hard requirement, not both."],
    keywords=["pbs require memory request", "pbs job without mem", "pbs select mem mandatory", "pbs node oom overcommit"],
    related=["default-mem-per-cpu", "cap-memory-per-cpu", "require-walltime"],
),
dict(
    slug="cap-memory-per-cpu",
    title="Cap memory per CPU in PBS job requests",
    description="PBS queuejob hook that rejects chunks asking for more memory per core than the nodes have, so jobs do not strand cores or sit unrunnable forever.",
    event="queuejob", category="submission-validation",
    summary="A chunk that asks for 1 core and most of a node's memory blocks the other cores on that node, and one that asks for more memory than any node has never runs. This hook catches both at submission.",
    how=["Parses each chunk of the select statement for ncpus and mem.",
         "Rejects a chunk whose mem exceeds MAX_CHUNK_MEM_GB, since it cannot fit on any node.",
         "Rejects a chunk whose mem per ncpus exceeds MAX_GB_PER_CPU unless the queue is exempt."],
    config=[("MAX_GB_PER_CPU", 8.0, "Highest memory per core allowed outside the exempt queues, in GB."),
            ("MAX_CHUNK_MEM_GB", 1024, "Memory of the largest node: no single chunk may ask for more."),
            ("HIMEM_QUEUES", ["himem"], "Queues where the per-core ratio is not enforced.")],
    body=RL + QN + SEL + '''
def main(e):
    job = e.job
    queue = _qname(job)
    for count, res in _chunks(job):
        if "mem" not in res:
            continue
        gb = pbs.size_to_kbytes(pbs.size(res["mem"])) / 1048576.0
        ncpus = int(res.get("ncpus", 1)) or 1
        if gb > MAX_CHUNK_MEM_GB:
            e.reject("chunk mem=%s is larger than the biggest node (%d GB); this "
                     "job could never run." % (res["mem"], MAX_CHUNK_MEM_GB))
        if queue not in HIMEM_QUEUES and gb / ncpus > MAX_GB_PER_CPU:
            e.reject("chunk asks for %.1f GB per core; the limit is %.1f GB. "
                     "Request more ncpus or submit to queue %s."
                     % (gb / ncpus, MAX_GB_PER_CPU,
                        HIMEM_QUEUES[0] if HIMEM_QUEUES else "a high-memory queue"))
    e.accept()
''',
    tests=[dict(name="ok ratio", job={"Resource_List": {"select": "1:ncpus=4:mem=16gb"}}, expect="accept"),
           dict(name="ratio too high", job={"Resource_List": {"select": "1:ncpus=1:mem=64gb"}}, expect="reject", match="per core"),
           dict(name="himem exempt", job={"queue": "himem", "Resource_List": {"select": "1:ncpus=1:mem=64gb"}}, expect="accept"),
           dict(name="bigger than node", job={"queue": "himem", "Resource_List": {"select": "1:ncpus=64:mem=4096gb"}}, expect="reject", match="never run")],
    caveats=["Old-style requests without select are not checked; combine with a hook that requires select syntax."],
    keywords=["pbs memory per core limit", "pbs mem ncpus ratio", "pbs job never runs too much memory", "pbs stranded cores"],
    related=["require-memory-request", "route-large-memory-jobs", "reject-oversized-chunks"],
),
dict(
    slug="cap-total-cores-per-job",
    title="Cap the total cores a single PBS job can request",
    description="PBS queuejob hook that adds up ncpus across all select chunks and rejects jobs above a per-queue core limit, before they clog the queue.",
    event="queuejob", category="submission-validation",
    summary="One oversized request can sit at the top of the queue and hold back everything behind it while the scheduler drains nodes for it. This hook sets a ceiling on job size per queue.",
    how=["Computes the job-wide core count from the select statement, or from Resource_List.ncpus for old-style requests.",
         "Looks up the limit for the submission queue.",
         "Rejects jobs above the limit with the number they asked for and the number allowed."],
    config=[("MAX_CORES", {"debug": 64, "workq": 2048}, "Largest total ncpus per job, per queue."),
            ("DEFAULT_MAX_CORES", 2048, "Limit for queues not listed."),
            ("EXEMPT_USERS", ["root"], "Users that are never rejected.")],
    body=RL + QN + SEL + TOT + '''
def main(e):
    job = e.job
    if e.requestor in EXEMPT_USERS:
        e.accept()
    cores = _total(job, "ncpus", 1)
    queue = _qname(job)
    limit = MAX_CORES.get(queue, DEFAULT_MAX_CORES)
    if cores > limit:
        e.reject("job requests %d cores; queue '%s' allows at most %d per job."
                 % (cores, queue or "default", limit))
    e.accept()
''',
    tests=[dict(name="small", job={"Resource_List": {"select": "4:ncpus=16"}}, expect="accept"),
           dict(name="too big for debug", job={"queue": "debug", "Resource_List": {"select": "4:ncpus=32"}}, expect="reject", match="128 cores"),
           dict(name="old style over", job={"Resource_List": {"ncpus": 4096}}, expect="reject")],
    keywords=["pbs max cores per job", "pbs limit job size", "pbs ncpus limit hook", "pbs large job blocks queue"],
    related=["cap-walltime-by-queue", "route-by-core-count", "limit-queued-core-hours-per-user"],
),
dict(
    slug="require-select-syntax",
    title="Reject old nodes= and ncpus= PBS requests",
    description="PBS queuejob hook that rejects the deprecated -l nodes= and bare -l ncpus= forms and tells users to write an explicit select and place request.",
    event="queuejob", category="submission-validation",
    summary="Old-style requests are converted by the server with rules most users do not know, and the result often differs from what they meant. Requiring select makes the request explicit and lets other hooks inspect it reliably.",
    how=["Rejects any job that sets Resource_List.nodes.",
         "Rejects jobs that set job-wide ncpus or mem without a select statement when REQUIRE_SELECT is True.",
         "Accepts jobs that use select, and jobs with no resource request at all if ALLOW_EMPTY is True."],
    config=[("REQUIRE_SELECT", True, "Also reject bare -l ncpus= and -l mem= requests."),
            ("ALLOW_EMPTY", True, "Accept jobs that request no ncpus, mem or nodes at all (they get the defaults).")],
    body=RL + '''
def main(e):
    job = e.job
    hint = "Use: qsub -l select=<chunks>:ncpus=<n>:mem=<size> -l place=<pack|scatter>"
    if _rl(job, "nodes") is not None:
        e.reject("-l nodes= is not accepted here. " + hint)
    if _rl(job, "select") is not None:
        e.accept()
    bare = _rl(job, "ncpus") is not None or _rl(job, "mem") is not None
    if bare and REQUIRE_SELECT:
        e.reject("-l ncpus= and -l mem= without select are not accepted here. " + hint)
    if not bare and not ALLOW_EMPTY:
        e.reject("No resources requested. " + hint)
    e.accept()
''',
    tests=[dict(name="select ok", job={"Resource_List": {"select": "1:ncpus=2:mem=2gb"}}, expect="accept"),
           dict(name="nodes rejected", job={"Resource_List": {"nodes": "2:ppn=8"}}, expect="reject", match="nodes="),
           dict(name="bare ncpus", job={"Resource_List": {"ncpus": 8}}, expect="reject", match="select"),
           dict(name="empty allowed", job={}, expect="accept")],
    caveats=["Third-party tools and old workflow managers often still emit -l nodes=; announce the change before enabling."],
    keywords=["pbs nodes ppn deprecated", "pbs select syntax required", "pbs reject -l nodes", "pbs pro select place"],
    related=["require-memory-request", "reject-oversized-chunks", "default-place-by-queue"],
),
dict(
    slug="reject-oversized-chunks",
    title="Reject PBS chunks larger than any node",
    description="PBS queuejob hook that compares each select chunk with the largest node shape on the cluster and rejects chunks that can never be placed.",
    event="queuejob", category="submission-validation",
    summary="A chunk with more ncpus or GPUs than any single node offers stays queued forever with a comment most users never read. Rejecting it at qsub gives an immediate, specific error.",
    how=["Parses every chunk of the select statement.",
         "Compares each listed resource against the per-node maximum in NODE_MAX.",
         "Rejects on the first chunk that does not fit, naming the resource and the maximum."],
    config=[("NODE_MAX", {"ncpus": 128, "ngpus": 8}, "Largest value of each integer resource available on one node."),
            ("MAX_CHUNKS", 4096, "Upper bound on the total number of chunks (the number of vnodes is a sensible value).")],
    custom=["ngpus"],
    body=RL + SEL + '''
def main(e):
    job = e.job
    chunks = _chunks(job)
    if sum(n for n, _ in chunks) > MAX_CHUNKS:
        e.reject("select asks for %d chunks; the cluster has at most %d."
                 % (sum(n for n, _ in chunks), MAX_CHUNKS))
    for _, res in chunks:
        for name, most in NODE_MAX.items():
            if name in res and int(res[name]) > most:
                e.reject("a chunk asks for %s=%s but no node has more than %d. "
                         "Split the request into more chunks."
                         % (name, res[name], most))
    e.accept()
''',
    tests=[dict(name="fits", job={"Resource_List": {"select": "2:ncpus=64:ngpus=4"}}, expect="accept"),
           dict(name="ncpus too big", job={"Resource_List": {"select": "1:ncpus=256"}}, expect="reject", match="ncpus=256"),
           dict(name="too many chunks", job={"Resource_List": {"select": "5000:ncpus=1"}}, expect="reject", match="chunks")],
    caveats=["NODE_MAX is static. Update it when node types are added, or generate it from pbsnodes output."],
    keywords=["pbs job can never run", "pbs chunk larger than node", "pbs insufficient resources ncpus", "pbs select validation"],
    related=["cap-memory-per-cpu", "cap-total-cores-per-job", "require-select-syntax"],
),
dict(
    slug="block-exclusive-placement",
    title="Block place=excl on shared PBS queues",
    description="PBS queuejob hook that rejects place=excl and place=exclhost requests outside listed queues, so small jobs cannot take whole nodes for themselves.",
    event="queuejob", category="submission-validation",
    summary="A two-core job with place=excl holds an entire node and the accounting only shows two cores. This hook keeps exclusive placement for the queues where whole-node use is intended.",
    how=["Reads Resource_List.place and splits it into its colon-separated parts.",
         "Accepts if neither excl nor exclhost is present, or the queue allows exclusive placement.",
         "Rejects otherwise, or rewrites the request to shared if REWRITE is True."],
    config=[("EXCL_QUEUES", ["wholenode", "bigmem"], "Queues where exclusive placement is allowed."),
            ("REWRITE", False, "Instead of rejecting, replace excl/exclhost with shared and accept.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    place = _rl(job, "place")
    if place is None or _qname(job) in EXCL_QUEUES:
        e.accept()
    parts = str(place).split(":")
    if "excl" not in parts and "exclhost" not in parts:
        e.accept()
    if REWRITE:
        parts = ["shared" if p in ("excl", "exclhost") else p for p in parts]
        job.Resource_List["place"] = pbs.place(":".join(parts))
        e.accept()
    e.reject("place=%s is only allowed in queue(s): %s"
             % (place, ", ".join(EXCL_QUEUES)))
''',
    tests=[dict(name="shared ok", job={"Resource_List": {"place": "scatter"}}, expect="accept"),
           dict(name="excl rejected", job={"Resource_List": {"place": "scatter:excl"}}, expect="reject", match="wholenode"),
           dict(name="allowed queue", job={"queue": "wholenode", "Resource_List": {"place": "exclhost"}}, expect="accept"),
           dict(name="rewrite", cfg={"REWRITE": True}, job={"Resource_List": {"place": "pack:excl"}}, expect="accept",
                check=["str(job.Resource_List['place']) == 'pack:shared'"])],
    keywords=["pbs place excl restrict", "pbs exclusive node small job", "pbs exclhost policy", "pbs place hook"],
    related=["default-place-by-queue", "require-whole-node-core-counts", "cap-total-cores-per-job"],
),
dict(
    slug="require-whole-node-core-counts",
    title="Require whole-node core counts in a PBS queue",
    description="PBS queuejob hook for whole-node queues: rejects select chunks whose ncpus is not the full core count of a node, so accounting matches real usage.",
    event="queuejob", category="submission-validation",
    summary="In a queue that hands out whole nodes, a chunk of 3 cores still occupies all of them but is charged for 3. This hook makes every chunk ask for the full node so the request and the charge agree.",
    how=["Applies only to queues listed in WHOLE_NODE_QUEUES.",
         "Checks that each select chunk asks for one of the core counts in NODE_CORE_COUNTS.",
         "Rejects other values and shows the accepted counts."],
    config=[("WHOLE_NODE_QUEUES", ["wholenode"], "Queues that allocate whole nodes."),
            ("NODE_CORE_COUNTS", [64, 128], "Core counts of the node types in those queues.")],
    body=RL + QN + SEL + '''
def main(e):
    job = e.job
    if _qname(job) not in WHOLE_NODE_QUEUES:
        e.accept()
    chunks = _chunks(job)
    if not chunks:
        e.reject("queue '%s' needs a select request of whole nodes, for example "
                 "-l select=2:ncpus=%d" % (_qname(job), NODE_CORE_COUNTS[0]))
    for _, res in chunks:
        if int(res.get("ncpus", 1)) not in NODE_CORE_COUNTS:
            e.reject("queue '%s' allocates whole nodes: ncpus per chunk must be "
                     "one of %s, got %s." % (_qname(job), NODE_CORE_COUNTS,
                                             res.get("ncpus", 1)))
    e.accept()
''',
    tests=[dict(name="other queue ignored", job={"queue": "workq", "Resource_List": {"select": "1:ncpus=3"}}, expect="accept"),
           dict(name="full node", job={"queue": "wholenode", "Resource_List": {"select": "4:ncpus=128"}}, expect="accept"),
           dict(name="partial", job={"queue": "wholenode", "Resource_List": {"select": "4:ncpus=3"}}, expect="reject", match="whole nodes")],
    keywords=["pbs whole node queue", "pbs ncpus must match node", "pbs exclusive node accounting", "pbs full node request"],
    related=["block-exclusive-placement", "default-place-by-queue", "route-by-core-count"],
),
dict(
    slug="restrict-submit-hosts",
    title="Allow PBS job submission only from login nodes",
    description="PBS queuejob hook that rejects qsub from hosts not matching an allowed pattern, for example from inside running jobs on compute nodes.",
    event="queuejob", category="submission-validation",
    summary="Jobs that submit jobs from compute nodes can multiply without limit and bypass login-node controls. This hook accepts submissions only from hosts you name.",
    how=["Reads the requestor host of the submission event.",
         "Matches it against the regular expressions in ALLOWED_HOST_PATTERNS.",
         "Rejects when nothing matches, unless the user is exempt."],
    config=[("ALLOWED_HOST_PATTERNS", [r"^login\d+", r"^pbs-server"], "Regular expressions matched against the submitting host name."),
            ("EXEMPT_USERS", ["root"], "Users allowed to submit from anywhere.")],
    imports="import re",
    body='''
def main(e):
    host = e.requestor_host or ""
    if e.requestor in EXEMPT_USERS:
        e.accept()
    for pat in ALLOWED_HOST_PATTERNS:
        if re.search(pat, host):
            e.accept()
    e.reject("Job submission from host '%s' is not allowed. Submit from a "
             "login node." % host)
''',
    tests=[dict(name="login node", requestor_host="login002.cluster", job={}, expect="accept"),
           dict(name="compute node", requestor_host="node017", job={}, expect="reject", match="node017"),
           dict(name="root anywhere", requestor="root", requestor_host="node017", job={}, expect="accept")],
    caveats=["Workflow engines that submit follow-up jobs from inside a job will break; give them a service host or use job dependencies.",
             "The server-side acl_hosts attribute does a similar job without a hook but gives no custom message."],
    keywords=["pbs restrict qsub host", "pbs submit from compute node", "pbs acl_hosts hook", "pbs recursive job submission"],
    related=["block-system-users", "throttle-submission-rate", "log-submissions-as-json"],
),
dict(
    slug="block-system-users",
    title="Block root and system accounts from running PBS jobs",
    description="PBS queuejob hook that rejects submissions from root, low-UID service accounts and a deny list, keeping system identities out of the batch queue.",
    event="queuejob", category="submission-validation",
    summary="Jobs run as root or as a service account bypass quotas and leave files other users cannot clean up. This hook refuses them at submission unless the account is explicitly allowed.",
    how=["Rejects requestors on the DENY_USERS list.",
         "Looks up the requestor's UID on the server host and rejects UIDs below MIN_UID.",
         "Accepts accounts listed in ALLOW_USERS regardless of UID."],
    config=[("MIN_UID", 1000, "Lowest UID allowed to submit jobs."),
            ("DENY_USERS", ["root", "nobody"], "Accounts that may never submit."),
            ("ALLOW_USERS", [], "Service accounts allowed even though their UID is low.")],
    imports="import pwd",
    body='''
def main(e):
    user = e.requestor
    if user in ALLOW_USERS:
        e.accept()
    if user in DENY_USERS:
        e.reject("User '%s' is not allowed to submit jobs." % user)
    try:
        uid = pwd.getpwnam(user).pw_uid
    except KeyError:
        # Unknown on the server host (for example a remote realm): let PBS decide.
        e.accept()
    if uid < MIN_UID:
        e.reject("Account '%s' (uid %d) is a system account and cannot submit "
                 "jobs." % (user, uid))
    e.accept()
''',
    tests=[dict(name="normal user unknown locally", requestor="alice", job={}, expect="accept"),
           dict(name="root denied", requestor="root", job={}, expect="reject", match="not allowed"),
           dict(name="low uid", requestor="daemon", job={}, expect="reject", match="system account"),
           dict(name="allowed service", requestor="daemon", cfg={"ALLOW_USERS": ["daemon"]}, job={}, expect="accept")],
    keywords=["pbs block root jobs", "pbs acl_roots", "pbs deny user submit", "pbs system account job"],
    related=["restrict-submit-hosts", "block-suspended-users", "require-account-string"],
),
dict(
    slug="cap-exported-environment-size",
    title="Cap the size of the environment passed to PBS jobs",
    description="PBS queuejob hook that rejects jobs whose exported environment (qsub -V or -v) is larger than a byte limit, which otherwise bloats the server database.",
    event="queuejob", category="submission-validation",
    summary="qsub -V copies the whole login environment, including shell functions and module state, into every job record. Large environments slow qstat, grow the datastore and can break job start on the execution host.",
    how=["Adds up the length of every name and value in the job's Variable_List.",
         "Rejects if the total is above MAX_ENV_BYTES or any single value is above MAX_VALUE_BYTES.",
         "The message names the largest variable so the user knows what to unset."],
    config=[("MAX_ENV_BYTES", 65536, "Largest total environment size accepted."),
            ("MAX_VALUE_BYTES", 16384, "Largest single variable value accepted.")],
    body='''
def main(e):
    env = e.job.Variable_List
    if not env:
        e.accept()
    total = 0
    biggest, biggest_len = "", 0
    for name in env.keys():
        size = len(str(name)) + len(str(env[name]))
        total += size
        if size > biggest_len:
            biggest, biggest_len = name, size
    if biggest_len > MAX_VALUE_BYTES:
        e.reject("Environment variable %s is %d bytes (limit %d). Unset it or "
                 "pass only what the job needs with qsub -v."
                 % (biggest, biggest_len, MAX_VALUE_BYTES))
    if total > MAX_ENV_BYTES:
        e.reject("Exported environment is %d bytes (limit %d); largest variable "
                 "is %s. Avoid qsub -V and pass named variables with -v."
                 % (total, MAX_ENV_BYTES, biggest))
    e.accept()
''',
    tests=[dict(name="small env", job={"Variable_List": {"A": "1"}}, expect="accept"),
           dict(name="huge value", job={"Variable_List": {"BASH_FUNC_x": "y" * 20000}}, expect="reject", match="BASH_FUNC_x"),
           dict(name="huge total", cfg={"MAX_ENV_BYTES": 100}, job={"Variable_List": {"A": "x" * 60, "B": "y" * 60}}, expect="reject", match="qsub -v")],
    keywords=["pbs qsub -V problems", "pbs variable_list too large", "pbs environment size limit", "pbs job env bloat"],
    related=["reject-dangerous-env-vars", "set-omp-threads-at-launch", "log-submissions-as-json"],
),
dict(
    slug="restrict-qalter-walltime-increase",
    title="Stop users extending PBS walltime with qalter",
    description="PBS modifyjob hook that lets only operators raise a job's walltime after submission, while still allowing users to lower it or alter other attributes.",
    event="modifyjob", category="submission-validation",
    summary="If users can qalter walltime upward, every limit checked at submission can be undone a minute later. This hook lets walltime go down for anyone and up only for listed operators.",
    how=["Ignores changes made by the server, scheduler or MoM.",
         "Compares the new walltime in the request with the job's current value.",
         "Rejects an increase unless the requestor is in OPERATORS; optionally blocks all walltime changes on running jobs."],
    config=[("OPERATORS", ["root"], "Users allowed to raise walltime."),
            ("LOCK_RUNNING_JOBS", True, "Also reject any user walltime change once the job is running.")],
    body=RL + SYSREQ + '''
def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    new = _rl(e.job, "walltime")
    if new is None:
        e.accept()  # this qalter does not touch walltime
    old = _rl(e.job_o, "walltime")
    running = e.job_o.job_state == pbs.JOB_STATE_RUNNING
    if running and LOCK_RUNNING_JOBS:
        e.reject("walltime of a running job can only be changed by an operator.")
    if old is not None and int(new) > int(old):
        e.reject("walltime can be lowered but not raised (%s -> %s). Ask the "
                 "operators if the job needs more time." % (old, new))
    e.accept()
''',
    tests=[dict(name="lower ok", job={"Resource_List": {"walltime": "01:00:00"}}, job_o={"job_state": "Q", "Resource_List": {"walltime": "02:00:00"}}, expect="accept"),
           dict(name="raise rejected", job={"Resource_List": {"walltime": "05:00:00"}}, job_o={"job_state": "Q", "Resource_List": {"walltime": "02:00:00"}}, expect="reject", match="lowered"),
           dict(name="running locked", job={"Resource_List": {"walltime": "01:00:00"}}, job_o={"job_state": "R", "Resource_List": {"walltime": "02:00:00"}}, expect="reject", match="running"),
           dict(name="scheduler", requestor="Scheduler", job={"Resource_List": {"walltime": "09:00:00"}}, job_o={"job_state": "R", "Resource_List": {"walltime": "02:00:00"}}, expect="accept"),
           dict(name="other attr", job={"Job_Name": "x"}, job_o={"job_state": "Q"}, expect="accept")],
    caveats=["Operators are a static list here; the hook does not read the server's managers and operators attributes."],
    keywords=["pbs qalter walltime restrict", "pbs modifyjob hook", "pbs users extend walltime", "pbs lock running job attributes"],
    related=["cap-walltime-by-queue", "lock-account-after-submission", "audit-qalter-changes"],
),
dict(
    slug="validate-job-dependencies",
    title="Validate PBS job dependencies at submission",
    description="PBS queuejob hook that checks every job ID named in -W depend exists and belongs to the submitter, so jobs do not wait forever on a typo.",
    event="queuejob", category="submission-validation",
    summary="A dependency on a job ID that never existed, or that belongs to someone else, leaves the new job held with no obvious reason. This hook checks the IDs while the user is still looking at the terminal.",
    how=["Parses the depend attribute into type and job ID pairs.",
         "Looks each job up on the server and rejects if it is unknown.",
         "Optionally rejects dependencies on other users' jobs and caps the number of dependencies."],
    config=[("REQUIRE_SAME_OWNER", True, "Reject dependencies on jobs owned by another user."),
            ("MAX_DEPENDENCIES", 50, "Largest number of job IDs in one depend list.")],
    body='''
def main(e):
    dep = e.job.depend
    if not dep:
        e.accept()
    ids = []
    for clause in str(dep).split(","):
        parts = clause.split(":")
        if parts[0] == "on":
            continue  # "on:count" carries a number, not job IDs
        ids.extend(p for p in parts[1:] if p)
    if len(ids) > MAX_DEPENDENCIES:
        e.reject("Too many dependencies (%d, limit %d)." % (len(ids), MAX_DEPENDENCIES))
    for jid in ids:
        jid = jid.split("@")[0]
        other = pbs.server().job(jid)
        if other is None:
            e.reject("Dependency on job %s, which does not exist (finished jobs "
                     "cannot be depended on)." % jid)
        owner = str(other.Job_Owner or "").split("@")[0]
        if REQUIRE_SAME_OWNER and owner != e.requestor:
            e.reject("Dependency on job %s, which belongs to %s." % (jid, owner))
    e.accept()
''',
    tests=[dict(name="no depend", job={}, expect="accept"),
           dict(name="valid", job={"depend": "afterok:10.pbs-server"}, server={"jobs": [{"id": "10.pbs-server", "Job_Owner": "alice@login001"}]}, expect="accept"),
           dict(name="missing", job={"depend": "afterok:99.pbs-server"}, expect="reject", match="does not exist"),
           dict(name="other owner", job={"depend": "afterany:10.pbs-server:11.pbs-server"}, server={"jobs": [{"id": "10.pbs-server", "Job_Owner": "alice@login001"}, {"id": "11.pbs-server", "Job_Owner": "bob@login001"}]}, expect="reject", match="bob")],
    caveats=["With job history enabled, finished jobs may still be returned by the server; the hook then accepts a dependency that PBS itself may reject."],
    keywords=["pbs depend afterok invalid job id", "pbs job held dependency", "pbs validate -W depend", "pbs dependency hook"],
    related=["require-walltime", "limit-queued-core-hours-per-user", "log-submissions-as-json"],
),
dict(
    slug="cap-deferred-start-time",
    title="Limit how far ahead PBS jobs can be deferred",
    description="PBS queuejob and modifyjob hook that rejects qsub -a start times further in the future than a set number of days, so queues are not used as calendars.",
    event="queuejob,modifyjob", category="submission-validation",
    summary="Jobs parked months ahead with qsub -a count against queue limits, survive maintenance in odd states and are usually forgotten. This hook limits the deferral window.",
    how=["Reads Execution_Time from the submission or the qalter request.",
         "Compares it with the current time plus MAX_DEFER_DAYS.",
         "Rejects later start times; leaves system-initiated changes alone."],
    config=[("MAX_DEFER_DAYS", 14, "Furthest a job may be deferred with qsub -a or qalter -a."),
            ("EXEMPT_USERS", ["root"], "Users that are never rejected.")],
    imports="import time",
    body=SYSREQ + '''
def main(e):
    if _is_system(e) or e.requestor in EXEMPT_USERS:
        e.accept()
    when = e.job.Execution_Time
    if not when:
        e.accept()
    horizon = time.time() + MAX_DEFER_DAYS * 86400
    if int(when) > horizon:
        e.reject("Start time is more than %d days ahead. Resubmit closer to the "
                 "date." % MAX_DEFER_DAYS)
    e.accept()
''',
    tests=[dict(name="no -a", job={}, expect="accept"),
           dict(name="next week", now=1800000000, job={"Execution_Time": 1800000000 + 7 * 86400}, expect="accept"),
           dict(name="next year", now=1800000000, job={"Execution_Time": 1800000000 + 365 * 86400}, expect="reject", match="14 days"),
           dict(name="qalter far", event="modifyjob", now=1800000000, job={"Execution_Time": 1800000000 + 365 * 86400}, expect="reject")],
    keywords=["pbs qsub -a limit", "pbs execution_time far future", "pbs deferred jobs policy", "pbs waiting state jobs"],
    related=["cap-walltime-by-queue", "limit-queued-core-hours-per-user", "defer-large-jobs-to-off-hours"],
),
dict(
    slug="require-rerunnable-in-preempt-queue",
    title="Require rerunnable jobs in a preemptible PBS queue",
    description="PBS queuejob hook that rejects qsub -r n in queues whose jobs may be preempted by requeue, and marks interactive work as not accepted there.",
    event="queuejob", category="submission-validation",
    summary="A low-priority queue that is preempted by requeue only works if its jobs can be rerun. A job submitted with -r n is killed instead of requeued, which surprises the user and wastes the run.",
    how=["Applies only to queues in PREEMPTIBLE_QUEUES.",
         "Rejects jobs with Rerunable set to false and interactive jobs, which cannot be rerun.",
         "With FORCE set, flips Rerunable to true instead of rejecting."],
    config=[("PREEMPTIBLE_QUEUES", ["scavenger", "low"], "Queues whose jobs are preempted by requeue."),
            ("FORCE", False, "Set Rerunable=True on the job instead of rejecting.")],
    body=QN + '''
def main(e):
    job = e.job
    queue = _qname(job)
    if queue not in PREEMPTIBLE_QUEUES:
        e.accept()
    if job.interactive:
        e.reject("Queue '%s' is preemptible; interactive jobs cannot be requeued "
                 "and are not accepted there." % queue)
    rerun = job.Rerunable
    if rerun is not None and str(rerun) in ("0", "False", "false", "n"):
        if FORCE:
            job.Rerunable = True
            e.accept()
        e.reject("Queue '%s' is preemptible: jobs must be rerunnable. Remove "
                 "'-r n' and make the job restart-safe." % queue)
    e.accept()
''',
    tests=[dict(name="other queue", job={"queue": "workq", "Rerunable": False}, expect="accept"),
           dict(name="rerunnable", job={"queue": "low", "Rerunable": True}, expect="accept"),
           dict(name="not rerunnable", job={"queue": "low", "Rerunable": False}, expect="reject", match="rerunnable"),
           dict(name="forced", cfg={"FORCE": True}, job={"queue": "low", "Rerunable": False}, expect="accept", check=["bool(job.Rerunable)"]),
           dict(name="interactive", job={"queue": "low", "interactive": 1}, expect="reject", match="interactive")],
    keywords=["pbs preemption requeue rerunnable", "pbs qsub -r n", "pbs scavenger queue", "pbs preempt_order requeue"],
    related=["set-preempt-targets-for-urgent-queue", "rerun-job-on-node-failure", "cap-interactive-walltime"],
),
]
