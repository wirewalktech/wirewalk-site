SCRIPTS = [
dict(
    slug="default-walltime-by-queue",
    title="Set a default PBS walltime per queue",
    description="PBS queuejob hook that fills in a per-queue default walltime when the user gave none, and tells the scheduler a realistic run time for backfill.",
    event="queuejob", category="defaults-autofill",
    summary="Without a walltime the scheduler assumes the queue maximum, which blocks backfill around the job. This hook assigns a short, per-queue default and logs that it did so.",
    how=["Accepts unchanged any job that already has a walltime.",
         "Looks up the default for the submission queue, or the fallback value.",
         "Sets Resource_List.walltime and writes a line to the server log."],
    config=[("DEFAULTS", {"debug": "00:15:00", "workq": "01:00:00", "long": "24:00:00"}, "Default walltime per queue."),
            ("FALLBACK", "01:00:00", "Default for queues not listed and for jobs submitted without -q.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    if _rl(job, "walltime") is not None:
        e.accept()
    value = DEFAULTS.get(_qname(job), FALLBACK)
    job.Resource_List["walltime"] = pbs.duration(value)
    pbs.logmsg(pbs.LOG_DEBUG, "%s: set walltime=%s for %s"
               % (e.hook_name, value, e.requestor))
    e.accept()
''',
    tests=[dict(name="already set", job={"Resource_List": {"walltime": "05:00:00"}}, expect="accept", check=["int(job.Resource_List['walltime']) == 18000"]),
           dict(name="filled", job={"queue": "debug"}, expect="accept", check=["int(job.Resource_List['walltime']) == 900", "'set walltime' in log"]),
           dict(name="fallback", job={}, expect="accept", check=["int(job.Resource_List['walltime']) == 3600"])],
    caveats=["resources_default.walltime on the queue does the same without a hook; use the hook when you want the value logged or computed."],
    keywords=["pbs default walltime", "pbs resources_default walltime hook", "pbs backfill no walltime", "pbs set walltime automatically"],
    related=["require-walltime", "cap-walltime-by-queue", "default-mem-per-cpu"],
),
dict(
    slug="default-mem-per-cpu",
    title="Fill in PBS memory from cores when none is requested",
    description="PBS queuejob hook that adds mem to every select chunk lacking one, sized as a fixed amount per requested core, so memory is always scheduled.",
    event="queuejob", category="defaults-autofill",
    summary="Users who only think in cores submit chunks with no memory, and the scheduler then packs them as if they use none. This hook gives each such chunk a proportional share of node memory.",
    how=["Parses the select statement chunk by chunk.",
         "For chunks without mem, adds mem equal to ncpus times MB_PER_CPU.",
         "Rewrites Resource_List.select, or sets job-wide mem for old-style requests."],
    config=[("MB_PER_CPU", 3800, "Memory to assign per requested core, in MB. Use node memory divided by node cores, minus headroom.")],
    body=RL + '''
def main(e):
    job = e.job
    sel = _rl(job, "select")
    if sel is None:
        if _rl(job, "mem") is None and _rl(job, "ncpus") is not None:
            job.Resource_List["mem"] = pbs.size("%dmb" % (int(_rl(job, "ncpus")) * MB_PER_CPU))
        e.accept()
    out, changed = [], False
    for part in str(sel).split("+"):
        fields = part.split(":")
        names = [f.split("=", 1)[0] for f in fields if "=" in f]
        if "mem" not in names:
            ncpus = 1
            for f in fields:
                if f.startswith("ncpus="):
                    ncpus = int(f.split("=", 1)[1])
            if fields == [part] and part.isdigit():
                fields.append("ncpus=1")
            fields.append("mem=%dmb" % (ncpus * MB_PER_CPU))
            changed = True
        out.append(":".join(fields))
    if changed:
        job.Resource_List["select"] = pbs.select("+".join(out))
    e.accept()
''',
    tests=[dict(name="untouched", job={"Resource_List": {"select": "2:ncpus=4:mem=1gb"}}, expect="accept", check=["str(job.Resource_List['select']) == '2:ncpus=4:mem=1gb'"]),
           dict(name="added", job={"Resource_List": {"select": "2:ncpus=4+1:ncpus=1:mem=2gb"}}, expect="accept", check=["str(job.Resource_List['select']) == '2:ncpus=4:mem=15200mb+1:ncpus=1:mem=2gb'"]),
           dict(name="old style", job={"Resource_List": {"ncpus": 2}}, expect="accept", check=["str(job.Resource_List['mem']) == '7600mb'"])],
    caveats=["default_chunk.mem on the server or queue gives a fixed per-chunk default without a hook; this hook is for a default that scales with ncpus."],
    keywords=["pbs default memory per core", "pbs default_chunk mem", "pbs mem per cpu hook", "pbs select add mem"],
    related=["require-memory-request", "cap-memory-per-cpu", "default-walltime-by-queue"],
),
dict(
    slug="default-place-by-queue",
    title="Set a default PBS place spec per queue",
    description="PBS queuejob hook that applies a per-queue default placement such as scatter:excl or pack when the job has no -l place, so MPI and serial queues behave.",
    event="queuejob", category="defaults-autofill",
    summary="The server-wide default placement suits either packed serial work or scattered MPI work, not both. This hook lets each queue have its own default while leaving explicit requests alone.",
    how=["Accepts unchanged any job that sets place.",
         "Looks up the submission queue in PLACE_BY_QUEUE.",
         "Sets Resource_List.place when the queue has an entry."],
    config=[("PLACE_BY_QUEUE", {"mpi": "scatter:excl", "serial": "pack:shared", "wholenode": "scatter:exclhost"}, "Default place value per queue.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    if _rl(job, "place") is not None:
        e.accept()
    value = PLACE_BY_QUEUE.get(_qname(job))
    if value:
        job.Resource_List["place"] = pbs.place(value)
    e.accept()
''',
    tests=[dict(name="explicit kept", job={"queue": "mpi", "Resource_List": {"place": "free"}}, expect="accept", check=["str(job.Resource_List['place']) == 'free'"]),
           dict(name="mpi default", job={"queue": "mpi"}, expect="accept", check=["str(job.Resource_List['place']) == 'scatter:excl'"]),
           dict(name="unlisted queue", job={"queue": "workq"}, expect="accept", check=["job.Resource_List['place'] is None"])],
    caveats=["resources_default.place on a queue achieves the same for jobs that arrive there; the hook also covers jobs later moved by routing."],
    keywords=["pbs default place", "pbs scatter excl default", "pbs place per queue", "pbs mpi job placement"],
    related=["block-exclusive-placement", "require-whole-node-core-counts", "default-walltime-by-queue"],
),
dict(
    slug="default-project-from-group",
    title="Set the PBS project from the user's Unix group",
    description="PBS queuejob hook that fills in the job project from a group-to-project map when the user did not pass -P, so accounting records are never blank.",
    event="queuejob", category="defaults-autofill",
    summary="Jobs submitted without -P carry the placeholder project and fall out of usage reports. This hook assigns a project from the submitter's primary group.",
    how=["Leaves jobs alone when the user set a real project.",
         "Resolves the requestor's primary group on the server host.",
         "Sets the project from GROUP_TO_PROJECT, or to the group name itself if USE_GROUP_NAME is True."],
    config=[("GROUP_TO_PROJECT", {"chem": "proj123", "physics": "proj456"}, "Map of Unix group to project name."),
            ("USE_GROUP_NAME", True, "For groups not in the map, use the group name as the project."),
            ("PLACEHOLDER", "_pbs_project_default", "Value PBS stores when no project is given.")],
    imports="import grp;import pwd",
    body='''
def main(e):
    job = e.job
    current = str(job.project) if job.project else ""
    if current and current != PLACEHOLDER:
        e.accept()
    try:
        group = grp.getgrgid(pwd.getpwnam(e.requestor).pw_gid).gr_name
    except KeyError:
        e.accept()
    project = GROUP_TO_PROJECT.get(group, group if USE_GROUP_NAME else None)
    if project:
        job.project = project
    e.accept()
''',
    tests=[dict(name="explicit project kept", job={"project": "mine"}, expect="accept", check=["str(job.project) == 'mine'"]),
           dict(name="from group", requestor="root", job={}, expect="accept", check=["str(job.project) == 'root'"]),
           dict(name="mapped", requestor="root", cfg={"GROUP_TO_PROJECT": {"root": "proj999"}}, job={"project": "_pbs_project_default"}, expect="accept", check=["str(job.project) == 'proj999'"]),
           dict(name="unknown user", requestor="nosuchuser", job={}, expect="accept", check=["job.project is None"])],
    caveats=["The group lookup runs on the server host, so the server must resolve the same users and groups as the login nodes."],
    keywords=["pbs default project", "pbs -P project hook", "pbs _pbs_project_default", "pbs accounting project from group"],
    related=["require-project", "require-account-string", "validate-account-from-file"],
),
dict(
    slug="set-omp-threads-at-launch",
    title="Set OMP_NUM_THREADS from the PBS allocation",
    description="PBS execjob_launch hook that sets OMP_NUM_THREADS and related thread-count variables to the cores assigned on the host when the job did not set them.",
    event="execjob_launch", category="defaults-autofill",
    summary="OpenMP and BLAS libraries default to one thread per core on the whole node, so a 4-core job on a 128-core node starts 128 threads. This hook sets the thread count to the cores the job was actually given on that host.",
    how=["Reads the ncpus assigned on the local vnodes from the event's vnode list.",
         "For each variable in THREAD_VARS that the job has not set, writes the core count into the launch environment.",
         "Leaves the environment alone if the count cannot be determined."],
    config=[("THREAD_VARS", ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "Environment variables to set."),
            ("OVERRIDE", False, "Overwrite values the user already set.")],
    body='''
def main(e):
    ncpus = 0
    for name in e.vnode_list.keys():
        try:
            val = e.vnode_list[name].resources_available["ncpus"]
        except Exception:
            val = None
        if val:
            ncpus += int(val)
    if ncpus <= 0:
        e.accept()
    for var in THREAD_VARS:
        if OVERRIDE or var not in e.env:
            e.env[var] = str(ncpus)
    e.accept()
''',
    tests=[dict(name="sets threads", vnodes=[{"name": "node001", "resources_available": {"ncpus": 4}}], expect="accept", check=["e.env['OMP_NUM_THREADS'] == '4'", "e.env['MKL_NUM_THREADS'] == '4'"]),
           dict(name="user value kept", env={"OMP_NUM_THREADS": "2"}, vnodes=[{"name": "node001", "resources_available": {"ncpus": 4}}], expect="accept", check=["e.env['OMP_NUM_THREADS'] == '2'", "e.env['MKL_NUM_THREADS'] == '4'"]),
           dict(name="unknown count", vnodes=[{"name": "node001"}], expect="accept", check=["'OMP_NUM_THREADS' not in e.env"])],
    caveats=["In execjob_launch the vnode list describes what is assigned to the job on this host; confirm on your version that resources_available.ncpus there is the job's share and not the node total.",
             "PBS already sets NCPUS and OMP_NUM_THREADS for many job types; check what your version does before adding this hook."],
    keywords=["pbs omp_num_threads", "pbs job too many threads", "pbs execjob_launch environment", "pbs mkl threads oversubscribe"],
    related=["export-site-variables-at-launch", "cap-exported-environment-size", "create-job-scratch-dir"],
),
dict(
    slug="export-site-variables-at-launch",
    title="Export site variables into every PBS job",
    description="PBS execjob_launch hook that adds site-wide environment variables, such as a cluster name and scratch root, to each job without touching user scripts.",
    event="execjob_launch", category="defaults-autofill",
    summary="Site paths and cluster names change over time and user scripts hard-code them. This hook injects a small set of variables at launch so scripts can refer to them by name.",
    how=["Expands {user}, {jobid} and {host} placeholders in each configured value.",
         "Adds each variable to the launch environment unless the job already defines it.",
         "Never touches PBS_ variables."],
    config=[("SITE_VARS", {"SITE_CLUSTER": "cluster1", "SITE_SCRATCH": "/scratch/{user}", "SITE_JOB_HOST": "{host}"}, "Variables to export. Placeholders: {user}, {jobid}, {host}."),
            ("OVERRIDE", False, "Overwrite values the job already has.")],
    body=OWNER + '''
def main(e):
    job = e.job
    ctx = {"user": _owner(job), "jobid": str(job.id),
           "host": pbs.get_local_nodename()}
    for name, template in SITE_VARS.items():
        if name.startswith("PBS_"):
            continue
        if OVERRIDE or name not in e.env:
            e.env[name] = template.format(**ctx)
    e.accept()
''',
    tests=[dict(name="exports", job={"euser": "alice"}, expect="accept", check=["e.env['SITE_SCRATCH'] == '/scratch/alice'", "e.env['SITE_JOB_HOST'] == 'node001'"]),
           dict(name="no override", job={"euser": "alice"}, env={"SITE_CLUSTER": "mine"}, expect="accept", check=["e.env['SITE_CLUSTER'] == 'mine'"]),
           dict(name="nothing to add", job={"euser": "alice"}, cfg={"SITE_VARS": {"A": "b"}}, env={"A": "user"}, expect="accept", check=["e.env['A'] == 'user'", "sets == []"]),
           dict(name="pbs vars skipped", job={"euser": "alice"}, cfg={"SITE_VARS": {"PBS_JOBID": "x", "A": "b"}}, expect="accept", check=["e.env['PBS_JOBID'] == '123.pbs-server'", "e.env['A'] == 'b'"])],
    keywords=["pbs set environment variable for all jobs", "pbs execjob_launch env", "pbs site environment hook", "pbs job environment defaults"],
    related=["set-omp-threads-at-launch", "create-job-scratch-dir", "cap-exported-environment-size"],
),
dict(
    slug="join-output-by-default",
    title="Join PBS stdout and stderr by default",
    description="PBS queuejob hook that sets Join_Path to oe when the user gave no -j option, halving the number of output files that jobs leave behind.",
    event="queuejob", category="defaults-autofill",
    summary="By default every job writes separate .o and .e files, which doubles file counts on shared filesystems and splits error messages from their context. This hook merges them unless the user chose otherwise.",
    how=["Checks whether the job sets Join_Path or an explicit Error_Path.",
         "If neither is set, sets Join_Path to the configured value.",
         "Skips interactive jobs, which have no output files."],
    config=[("JOIN_VALUE", "oe", "Value for Join_Path: oe merges stderr into stdout, eo the reverse.")],
    body='''
def main(e):
    job = e.job
    if job.interactive or job.Join_Path or job.Error_Path:
        e.accept()
    job.Join_Path = JOIN_VALUE
    e.accept()
''',
    tests=[dict(name="joined", job={}, expect="accept", check=["str(job.Join_Path) == 'oe'"]),
           dict(name="explicit error path", job={"Error_Path": "login001:/home/alice/err.txt"}, expect="accept", check=["job.Join_Path is None"]),
           dict(name="user chose n", job={"Join_Path": "n"}, expect="accept", check=["str(job.Join_Path) == 'n'"])],
    keywords=["pbs join stdout stderr", "pbs -j oe default", "pbs too many output files", "pbs join_path hook"],
    related=["restrict-output-paths", "sanitize-job-name", "default-walltime-by-queue"],
),
dict(
    slug="enable-shrink-to-fit",
    title="Turn long PBS jobs into shrink-to-fit jobs",
    description="PBS queuejob hook that converts a plain walltime into a min_walltime and max_walltime pair in chosen queues, so jobs can start early in backfill gaps.",
    event="queuejob", category="defaults-autofill",
    summary="Checkpointing jobs can use whatever time is free before a reservation or maintenance window, but only if they are submitted as shrink-to-fit. This hook converts jobs in opt-in queues automatically.",
    how=["Applies to queues in STF_QUEUES when the job sets walltime but neither min_walltime nor max_walltime.",
         "Sets max_walltime to the requested walltime and min_walltime to a fraction of it, with a floor.",
         "Leaves every other job unchanged."],
    config=[("STF_QUEUES", ["flex"], "Queues whose jobs tolerate a shorter run (they checkpoint and restart)."),
            ("MIN_FRACTION", 0.25, "min_walltime as a fraction of the requested walltime."),
            ("MIN_FLOOR_SECONDS", 1800, "Never set min_walltime below this.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    wt = _rl(job, "walltime")
    if _qname(job) not in STF_QUEUES or wt is None:
        e.accept()
    if _rl(job, "min_walltime") is not None or _rl(job, "max_walltime") is not None:
        e.accept()
    low = max(int(int(wt) * MIN_FRACTION), MIN_FLOOR_SECONDS)
    if low >= int(wt):
        e.accept()  # too short to be worth shrinking
    job.Resource_List["max_walltime"] = pbs.duration(int(wt))
    job.Resource_List["min_walltime"] = pbs.duration(low)
    e.accept()
''',
    tests=[dict(name="converted", job={"queue": "flex", "Resource_List": {"walltime": "08:00:00"}}, expect="accept", check=["int(job.Resource_List['min_walltime']) == 7200", "int(job.Resource_List['max_walltime']) == 28800"]),
           dict(name="other queue", job={"queue": "workq", "Resource_List": {"walltime": "08:00:00"}}, expect="accept", check=["job.Resource_List['min_walltime'] is None"]),
           dict(name="too short", job={"queue": "flex", "Resource_List": {"walltime": "00:20:00"}}, expect="accept", check=["job.Resource_List['min_walltime'] is None"])],
    caveats=["The scheduler sets the real walltime when it starts a shrink-to-fit job; the application must read the time it was given and checkpoint before it ends.",
             "Confirm on your version how the server treats a job that carries walltime together with min_walltime."],
    keywords=["pbs shrink to fit", "pbs min_walltime max_walltime", "pbs backfill before maintenance", "pbs stf jobs"],
    related=["default-walltime-by-queue", "hold-jobs-crossing-maintenance", "cap-walltime-by-queue"],
),
dict(
    slug="tolerate-node-failures-for-large-jobs",
    title="Let large PBS jobs tolerate node failures at start",
    description="PBS queuejob hook that sets tolerate_node_failures=job_start on jobs above a chunk count, so one bad node at startup does not requeue the whole job.",
    event="queuejob", category="defaults-autofill",
    summary="The more nodes a job spans, the more likely one of them fails its prologue or join and sends the whole job back to the queue. Marking big jobs as failure-tolerant at start lets PBS continue with healthy nodes when paired with a node-release hook.",
    how=["Counts the chunks in the select statement.",
         "For jobs at or above MIN_CHUNKS that do not set the attribute, sets tolerate_node_failures to job_start.",
         "Leaves smaller jobs and explicit user choices alone."],
    config=[("MIN_CHUNKS", 64, "Chunk count at which the attribute is set."),
            ("VALUE", "job_start", "Value to set: job_start or all.")],
    body=RL + SEL + '''
def main(e):
    job = e.job
    if job.tolerate_node_failures:
        e.accept()
    if sum(n for n, _ in _chunks(job)) >= MIN_CHUNKS:
        job.tolerate_node_failures = VALUE
    e.accept()
''',
    tests=[dict(name="large job", job={"Resource_List": {"select": "128:ncpus=32"}}, expect="accept", check=["job.tolerate_node_failures == 'job_start'"]),
           dict(name="small job", job={"Resource_List": {"select": "2:ncpus=32"}}, expect="accept", check=["job.tolerate_node_failures is None"]),
           dict(name="user choice kept", job={"tolerate_node_failures": "none", "Resource_List": {"select": "128:ncpus=32"}}, expect="accept", check=["job.tolerate_node_failures == 'none'"])],
    caveats=["The attribute only helps if the job requested spare chunks or a launch hook calls release_nodes to drop failed nodes; on its own it changes little.",
             "Needs a PBS version with reliable job startup (18.x or later)."],
    keywords=["pbs tolerate_node_failures", "pbs reliable job startup", "pbs large job requeue node failure", "pbs release_nodes hook"],
    related=["rerun-job-on-node-failure", "check-filesystems-before-job", "cap-total-cores-per-job"],
),
dict(
    slug="set-sandbox-private-by-queue",
    title="Run PBS jobs in a private sandbox per queue",
    description="PBS queuejob hook that sets sandbox=PRIVATE for jobs in listed queues, so each job stages and runs in its own directory that PBS removes afterwards.",
    event="queuejob", category="defaults-autofill",
    summary="Jobs that run in the home directory leave temporary files behind and collide with each other. In queues meant for throwaway work, a private sandbox gives every job its own staging and execution directory.",
    how=["Applies to queues in PRIVATE_QUEUES.",
         "Sets the job's sandbox attribute to PRIVATE unless the user already chose a value.",
         "Leaves other queues at the default (HOME)."],
    config=[("PRIVATE_QUEUES", ["ci", "scavenger"], "Queues whose jobs get sandbox=PRIVATE.")],
    body=QN + '''
def main(e):
    job = e.job
    if _qname(job) in PRIVATE_QUEUES and not job.sandbox:
        job.sandbox = "PRIVATE"
    e.accept()
''',
    tests=[dict(name="set", job={"queue": "ci"}, expect="accept", check=["str(job.sandbox) == 'PRIVATE'"]),
           dict(name="other queue", job={"queue": "workq"}, expect="accept", check=["job.sandbox is None"]),
           dict(name="user value kept", job={"queue": "ci", "sandbox": "HOME"}, expect="accept", check=["str(job.sandbox) == 'HOME'"])],
    caveats=["With a private sandbox, output must be staged out or written to an absolute path; tell users before enabling.",
             "The sandbox location comes from $jobdir_root in the MoM config."],
    keywords=["pbs sandbox private", "pbs jobdir_root", "pbs job staging directory", "pbs -W sandbox=PRIVATE"],
    related=["create-job-scratch-dir", "remove-job-scratch-dir", "join-output-by-default"],
),
dict(
    slug="set-default-job-umask",
    title="Set a site umask for PBS job output files",
    description="PBS queuejob hook that gives jobs a site umask such as 027 when the user set none, so project groups can read job output, and blocks world-writable.",
    event="queuejob", category="defaults-autofill",
    summary="MoM creates a job's stdout and stderr with umask 077 unless the job carries a umask attribute, so teammates cannot read each other's output. This hook applies a site default and refuses values that allow world write.",
    how=["Checks whether the job already carries a umask attribute.",
         "If not, sets it to DEFAULT_UMASK.",
         "Rejects user-supplied umasks that leave files world-writable when BLOCK_WORLD_WRITABLE is True."],
    config=[("DEFAULT_UMASK", "027", "umask applied to job output files when none is given, as octal digits."),
            ("BLOCK_WORLD_WRITABLE", True, "Reject -W umask values that allow world write.")],
    body='''
def main(e):
    job = e.job
    if job.umask is None or str(job.umask) == "":
        # PBS keeps the digits as a decimal number and MoM reads them back as
        # octal, so 027 is stored as 27.
        job.umask = int(DEFAULT_UMASK)
        e.accept()
    digits = str(job.umask).zfill(3)
    if BLOCK_WORLD_WRITABLE and not int(digits[-1]) & 2:
        e.reject("umask %s would create world-writable output files." % digits)
    e.accept()
''',
    tests=[dict(name="default applied", job={}, expect="accept", check=["int(job.umask) == 27"]),
           dict(name="user 022 ok", job={"umask": 22}, expect="accept"),
           dict(name="world writable", job={"umask": 0}, expect="reject", match="world-writable")],
    caveats=["The digits-as-decimal storage was read from resmom/start_exec.c; confirm with qsub -W umask=022 and qstat -f on your version."],
    keywords=["pbs job umask", "pbs output file permissions", "pbs -W umask", "pbs job output group readable"],
    related=["restrict-output-paths", "join-output-by-default", "set-sandbox-private-by-queue"],
),
# ------------------------------------------------------------ queue routing
dict(
    slug="route-gpu-jobs-to-gpu-queue",
    title="Route PBS jobs that request GPUs to the GPU queue",
    description="PBS queuejob hook that moves any job requesting ngpus into the GPU queue when the user did not choose a queue, and rejects GPU requests elsewhere.",
    event="queuejob", category="queue-routing",
    summary="Users forget -q gpu, and a GPU request in a CPU queue either never runs or runs with the wrong limits. This hook puts GPU work where it belongs at submission.",
    how=["Adds up ngpus across the select chunks.",
         "If GPUs are requested and no queue was named, sets the job's queue to GPU_QUEUE.",
         "If a non-GPU queue was named explicitly, rejects or moves the job according to MOVE_EXPLICIT."],
    config=[("GPU_QUEUE", "gpu", "Queue that serves GPU nodes."),
            ("OTHER_GPU_QUEUES", ["gpu-debug", "interactive-gpu"], "Other queues where GPU requests are valid."),
            ("MOVE_EXPLICIT", False, "Move jobs that named a non-GPU queue instead of rejecting them.")],
    custom=["ngpus"],
    body=RL + QN + SEL + TOT + '''
def main(e):
    job = e.job
    if _total(job, "ngpus") <= 0:
        e.accept()
    queue = _qname(job)
    if queue == GPU_QUEUE or queue in OTHER_GPU_QUEUES:
        e.accept()
    if queue and not MOVE_EXPLICIT:
        e.reject("This job requests GPUs but queue '%s' has none. Use -q %s."
                 % (queue, GPU_QUEUE))
    target = pbs.server().queue(GPU_QUEUE)
    if target is None:
        e.reject("GPU queue '%s' does not exist; contact the administrators."
                 % GPU_QUEUE)
    job.queue = target
    e.accept()
''',
    tests=[dict(name="cpu job untouched", job={"Resource_List": {"select": "1:ncpus=4"}}, expect="accept", check=["not job.queue"]),
           dict(name="routed", job={"Resource_List": {"select": "1:ncpus=4:ngpus=2"}}, server={"queues": [{"name": "gpu"}]}, expect="accept", check=["str(job.queue) == 'gpu'"]),
           dict(name="wrong queue", job={"queue": "workq", "Resource_List": {"select": "1:ncpus=4:ngpus=2"}}, expect="reject", match="-q gpu"),
           dict(name="gpu debug ok", job={"queue": "gpu-debug", "Resource_List": {"ngpus": 1}}, expect="accept")],
    caveats=["ngpus is a site-defined custom resource; the name must match what your GPU nodes advertise."],
    keywords=["pbs gpu queue routing", "pbs ngpus wrong queue", "pbs hook set queue", "pbs route gpu jobs"],
    related=["require-gpu-request-in-gpu-queue", "cap-gpus-per-job", "route-by-walltime"],
),
dict(
    slug="route-by-walltime",
    title="Route PBS jobs to short, medium or long queues",
    description="PBS queuejob hook that picks the queue from the requested walltime when the user named none, so short jobs get the fast queue without thinking about it.",
    event="queuejob", category="queue-routing",
    summary="Most users submit everything to the default queue, so short jobs wait behind long ones even when a short queue exists. This hook sorts jobs by walltime at submission.",
    how=["Only acts when the job did not name a queue, or named the routing queue.",
         "Walks the (limit, queue) table in order and picks the first queue whose limit covers the walltime.",
         "Rejects jobs longer than every limit."],
    config=[("TIERS", [["02:00:00", "short"], ["24:00:00", "medium"], ["168:00:00", "long"]], "Ordered list of [max walltime, queue]."),
            ("ROUTING_QUEUE", "workq", "Queue name that means 'choose for me'."),
            ("NO_WALLTIME_QUEUE", "short", "Queue for jobs with no walltime; they should get a short default there.")],
    body=RL + QN + '''
def main(e):
    job = e.job
    queue = _qname(job)
    if queue and queue != ROUTING_QUEUE:
        e.accept()
    wt = _rl(job, "walltime")
    target = NO_WALLTIME_QUEUE
    if wt is not None:
        target = None
        for limit, name in TIERS:
            if int(wt) <= int(pbs.duration(limit)):
                target = name
                break
        if target is None:
            e.reject("walltime %s is longer than any queue allows (%s)."
                     % (wt, TIERS[-1][0]))
    dest = pbs.server().queue(target)
    if dest is None:
        e.reject("queue '%s' does not exist; contact the administrators." % target)
    job.queue = dest
    e.accept()
''',
    tests=[dict(name="short", job={"Resource_List": {"walltime": "00:30:00"}}, server={"queues": [{"name": "short"}, {"name": "medium"}, {"name": "long"}]}, expect="accept", check=["str(job.queue) == 'short'"]),
           dict(name="long", job={"queue": "workq", "Resource_List": {"walltime": "100:00:00"}}, server={"queues": [{"name": "short"}, {"name": "medium"}, {"name": "long"}]}, expect="accept", check=["str(job.queue) == 'long'"]),
           dict(name="explicit kept", job={"queue": "medium", "Resource_List": {"walltime": "00:30:00"}}, expect="accept", check=["str(job.queue) == 'medium'"]),
           dict(name="too long", job={"Resource_List": {"walltime": "400:00:00"}}, expect="reject", match="longer than any queue")],
    caveats=["A PBS routing queue with resources_max.walltime on each destination does the same natively; the hook gives an immediate error and a single table."],
    keywords=["pbs route queue by walltime", "pbs routing queue alternative", "pbs short queue automatic", "pbs hook job.queue"],
    related=["cap-walltime-by-queue", "route-by-core-count", "route-large-memory-jobs"],
),
dict(
    slug="route-large-memory-jobs",
    title="Route high-memory PBS jobs to the himem queue",
    description="PBS queuejob hook that sends jobs whose memory per chunk exceeds standard node memory to the high-memory queue, and keeps small jobs out of it.",
    event="queuejob", category="queue-routing",
    summary="High-memory nodes are few, so they should run only the jobs that cannot fit elsewhere. This hook routes by the largest chunk: big chunks go to himem, small chunks are refused there.",
    how=["Finds the largest mem value of any select chunk.",
         "Routes jobs above STANDARD_NODE_GB to HIMEM_QUEUE when no queue was named.",
         "Rejects jobs that name HIMEM_QUEUE but would fit on a standard node."],
    config=[("STANDARD_NODE_GB", 256, "Usable memory of a standard node in GB."),
            ("HIMEM_QUEUE", "himem", "Queue that serves the large-memory nodes."),
            ("BLOCK_SMALL_IN_HIMEM", True, "Reject jobs in the himem queue that fit on a standard node.")],
    body=RL + QN + SEL + '''
def main(e):
    job = e.job
    sizes = [pbs.size_to_kbytes(pbs.size(r["mem"])) / 1048576.0
             for _, r in _chunks(job) if "mem" in r]
    if not sizes and _rl(job, "mem") is not None:
        sizes = [pbs.size_to_kbytes(_rl(job, "mem")) / 1048576.0]
    biggest = max(sizes) if sizes else 0.0
    queue = _qname(job)
    if biggest > STANDARD_NODE_GB:
        if not queue:
            dest = pbs.server().queue(HIMEM_QUEUE)
            if dest is None:
                e.reject("queue '%s' does not exist." % HIMEM_QUEUE)
            job.queue = dest
        elif queue != HIMEM_QUEUE:
            e.reject("A %.0f GB chunk does not fit on nodes of queue '%s'. "
                     "Use -q %s." % (biggest, queue, HIMEM_QUEUE))
    elif queue == HIMEM_QUEUE and BLOCK_SMALL_IN_HIMEM:
        e.reject("Queue '%s' is for chunks above %d GB; this job's largest "
                 "chunk is %.0f GB." % (HIMEM_QUEUE, STANDARD_NODE_GB, biggest))
    e.accept()
''',
    tests=[dict(name="small stays", job={"Resource_List": {"select": "1:ncpus=4:mem=32gb"}}, expect="accept", check=["not job.queue"]),
           dict(name="big routed", job={"Resource_List": {"select": "1:ncpus=4:mem=900gb"}}, server={"queues": [{"name": "himem"}]}, expect="accept", check=["str(job.queue) == 'himem'"]),
           dict(name="small in himem", job={"queue": "himem", "Resource_List": {"select": "1:ncpus=4:mem=32gb"}}, expect="reject", match="above 256 GB"),
           dict(name="big in workq", job={"queue": "workq", "Resource_List": {"mem": "512gb"}}, expect="reject", match="-q himem")],
    keywords=["pbs himem queue", "pbs route by memory", "pbs large memory nodes policy", "pbs keep small jobs off bigmem"],
    related=["cap-memory-per-cpu", "route-by-walltime", "route-gpu-jobs-to-gpu-queue"],
),
dict(
    slug="route-by-core-count",
    title="Route PBS jobs by total core count",
    description="PBS queuejob hook that sends single-node jobs and multi-node jobs to different queues based on total ncpus, when the user did not pick a queue.",
    event="queuejob", category="queue-routing",
    summary="Serial and small threaded jobs fragment the nodes that large MPI jobs need. Splitting them into separate queues, mapped to separate node pools, keeps both moving.",
    how=["Computes total cores from the select statement.",
         "Only acts on jobs that named no queue.",
         "Sets the queue to SMALL_QUEUE at or below the threshold, LARGE_QUEUE above it."],
    config=[("SMALL_MAX_CORES", 32, "Jobs with at most this many cores go to SMALL_QUEUE."),
            ("SMALL_QUEUE", "small", "Queue for small jobs."),
            ("LARGE_QUEUE", "large", "Queue for everything bigger.")],
    body=RL + QN + SEL + TOT + '''
def main(e):
    job = e.job
    if _qname(job):
        e.accept()
    cores = _total(job, "ncpus", 1) or 1
    name = SMALL_QUEUE if cores <= SMALL_MAX_CORES else LARGE_QUEUE
    dest = pbs.server().queue(name)
    if dest is None:
        e.reject("queue '%s' does not exist; contact the administrators." % name)
    job.queue = dest
    e.accept()
''',
    tests=[dict(name="small", job={"Resource_List": {"select": "1:ncpus=8"}}, server={"queues": [{"name": "small"}, {"name": "large"}]}, expect="accept", check=["str(job.queue) == 'small'"]),
           dict(name="large", job={"Resource_List": {"select": "16:ncpus=64"}}, server={"queues": [{"name": "small"}, {"name": "large"}]}, expect="accept", check=["str(job.queue) == 'large'"]),
           dict(name="explicit", job={"queue": "debug", "Resource_List": {"select": "16:ncpus=64"}}, expect="accept", check=["str(job.queue) == 'debug'"]),
           dict(name="missing queue", job={}, expect="reject", match="does not exist")],
    keywords=["pbs route by ncpus", "pbs small and large job queues", "pbs serial jobs fragment nodes", "pbs queue by job size"],
    related=["route-by-walltime", "cap-total-cores-per-job", "require-whole-node-core-counts"],
),
dict(
    slug="route-by-unix-group",
    title="Route PBS jobs to a queue by Unix group",
    description="PBS queuejob hook that places jobs in a group-specific queue when the submitter belongs to a mapped Unix group and did not name a queue.",
    event="queuejob", category="queue-routing",
    summary="Groups that bought nodes expect their jobs to land on them without remembering a queue name. This hook maps group membership to a queue at submission.",
    how=["Only acts on jobs that named no queue.",
         "Collects the requestor's primary and supplementary groups on the server host.",
         "Uses the first GROUP_QUEUES entry that matches, in the order listed."],
    config=[("GROUP_QUEUES", [["chem", "chem-q"], ["physics", "phys-q"]], "Ordered list of [unix group, queue]. First match wins.")],
    imports="import grp;import pwd",
    body=QN + '''
def _groups(user):
    try:
        pw = pwd.getpwnam(user)
    except KeyError:
        return set()
    names = set([grp.getgrgid(pw.pw_gid).gr_name])
    names.update(g.gr_name for g in grp.getgrall() if user in g.gr_mem)
    return names


def main(e):
    job = e.job
    if _qname(job):
        e.accept()
    mine = _groups(e.requestor)
    for group, queue in GROUP_QUEUES:
        if group in mine:
            dest = pbs.server().queue(queue)
            if dest is not None:
                job.queue = dest
            break
    e.accept()
''',
    tests=[dict(name="no mapping", requestor="root", job={}, expect="accept", check=["not job.queue"]),
           dict(name="mapped", requestor="root", cfg={"GROUP_QUEUES": [["root", "admin-q"]]}, server={"queues": [{"name": "admin-q"}]}, job={}, expect="accept", check=["str(job.queue) == 'admin-q'"]),
           dict(name="explicit kept", requestor="root", cfg={"GROUP_QUEUES": [["root", "admin-q"]]}, job={"queue": "workq"}, expect="accept", check=["str(job.queue) == 'workq'"])],
    caveats=["grp.getgrall() can be slow against large LDAP directories; raise the hook alarm or cache group data if submissions slow down."],
    keywords=["pbs queue per group", "pbs condo nodes queue", "pbs route by group", "pbs acl_groups routing"],
    related=["block-direct-submission-to-execution-queues", "default-project-from-group", "route-by-core-count"],
),
dict(
    slug="block-direct-submission-to-execution-queues",
    title="Force PBS submissions through the routing queue",
    description="PBS queuejob hook that rejects qsub -q to internal execution queues, so every job enters through the routing queue and gets the same checks.",
    event="queuejob", category="queue-routing",
    summary="When users submit straight to an execution queue they skip the routing rules that sort jobs by size and time. This hook closes that door while leaving listed queues open.",
    how=["Accepts jobs with no queue or a queue in OPEN_QUEUES.",
         "Rejects submissions that name any other queue, unless the user is exempt.",
         "The message lists the queues users may name."],
    config=[("OPEN_QUEUES", ["workq", "debug", "interactive"], "Queues users may submit to directly."),
            ("EXEMPT_USERS", ["root"], "Users who may submit anywhere.")],
    body=QN + '''
def main(e):
    queue = _qname(e.job)
    if not queue or queue in OPEN_QUEUES or e.requestor in EXEMPT_USERS:
        e.accept()
    e.reject("Queue '%s' does not accept direct submissions. Submit to one of: "
             "%s" % (queue, ", ".join(OPEN_QUEUES)))
''',
    tests=[dict(name="default", job={}, expect="accept"),
           dict(name="open queue", job={"queue": "debug"}, expect="accept"),
           dict(name="internal queue", job={"queue": "long-exec"}, expect="reject", match="workq, debug"),
           dict(name="root ok", requestor="root", job={"queue": "long-exec"}, expect="accept")],
    caveats=["Setting from_route_only=True on the execution queues is the native way to do this; the hook adds a friendlier message and an exemption list."],
    keywords=["pbs from_route_only", "pbs routing queue enforce", "pbs block qsub -q", "pbs execution queue direct submit"],
    related=["restrict-qmove-destinations", "route-by-walltime", "route-by-unix-group"],
),
dict(
    slug="restrict-qmove-destinations",
    title="Control which PBS queues users can qmove jobs into",
    description="PBS movejob hook that stops users moving jobs into restricted queues or out of reservation queues with qmove, while operators keep full control.",
    event="movejob", category="queue-routing",
    summary="qmove lets a user sidestep the checks made at submission by moving a queued job into a queue with looser limits. This hook applies a simple allow table to moves.",
    how=["Ignores moves made by the server, the scheduler and listed operators.",
         "Rejects moves into queues on the PROTECTED_DESTINATIONS list.",
         "Rejects moves out of queues whose name starts with a reservation prefix."],
    config=[("PROTECTED_DESTINATIONS", ["priority", "himem", "gpu"], "Queues users may not move jobs into."),
            ("LOCKED_SOURCE_PREFIXES", ["R", "S"], "Jobs in queues starting with these prefixes followed by a digit (reservation queues) cannot be moved out."),
            ("OPERATORS", ["root"], "Users exempt from the checks.")],
    imports="import re",
    body=SYSREQ + '''
def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    dest = str(e.job.queue) if e.job.queue else ""
    src = str(e.src_queue) if e.src_queue else ""
    if dest in PROTECTED_DESTINATIONS:
        e.reject("Jobs cannot be moved into queue '%s'. Delete and resubmit "
                 "with -q %s." % (dest, dest))
    for prefix in LOCKED_SOURCE_PREFIXES:
        if re.match(r"^%s\\d+$" % re.escape(prefix), src):
            e.reject("Jobs cannot be moved out of reservation queue '%s'." % src)
    e.accept()
''',
    tests=[dict(name="plain move", job={"queue": "long"}, src_queue="workq", expect="accept"),
           dict(name="into protected", job={"queue": "priority"}, src_queue="workq", expect="reject", match="priority"),
           dict(name="out of reservation", job={"queue": "workq"}, src_queue="R1234", expect="reject", match="reservation"),
           dict(name="scheduler", requestor="Scheduler", job={"queue": "priority"}, src_queue="workq", expect="accept")],
    caveats=["Routing-queue moves are made by the server and are accepted; only user and operator qmove requests are filtered."],
    keywords=["pbs qmove restrict", "pbs movejob hook", "pbs move job between queues policy", "pbs bypass queue limits qmove"],
    related=["block-direct-submission-to-execution-queues", "recheck-limits-on-qmove", "restrict-qalter-walltime-increase"],
),
dict(
    slug="recheck-limits-on-qmove",
    title="Re-check walltime and size limits on PBS qmove",
    description="PBS movejob hook that applies the destination queue's walltime and core limits when a job is moved, since queuejob hooks never see qmove.",
    event="movejob", category="queue-routing",
    summary="Limits enforced in a queuejob hook are checked once, at submission. A job moved later with qmove arrives in its new queue unchecked, so this hook repeats the size and time checks for the destination.",
    how=["Reads the job's walltime and total cores from its existing resource list.",
         "Looks up the destination queue's limits in the LIMITS table.",
         "Rejects the move when the job exceeds either limit."],
    config=[("LIMITS", {"debug": {"walltime": "00:30:00", "cores": 64}, "short": {"walltime": "02:00:00", "cores": 1024}}, "Per-queue limits applied to moved jobs. Queues not listed are not checked."),
            ("OPERATORS", ["root"], "Users exempt from the checks.")],
    body=RL + SEL + TOT + SYSREQ + '''
def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    job = e.job
    dest = str(job.queue) if job.queue else ""
    lim = LIMITS.get(dest)
    if not lim:
        e.accept()
    wt = _rl(job, "walltime")
    if "walltime" in lim and wt is not None and \\
            int(wt) > int(pbs.duration(lim["walltime"])):
        e.reject("Job walltime %s exceeds the %s limit of queue '%s'."
                 % (wt, lim["walltime"], dest))
    cores = _total(job, "ncpus", 1)
    if "cores" in lim and cores > lim["cores"]:
        e.reject("Job uses %d cores; queue '%s' allows %d."
                 % (cores, dest, lim["cores"]))
    e.accept()
''',
    tests=[dict(name="fits", job={"queue": "debug", "Resource_List": {"walltime": "00:10:00", "select": "1:ncpus=8"}}, expect="accept"),
           dict(name="too long", job={"queue": "debug", "Resource_List": {"walltime": "10:00:00", "select": "1:ncpus=8"}}, expect="reject", match="walltime"),
           dict(name="too big", job={"queue": "debug", "Resource_List": {"walltime": "00:10:00", "select": "4:ncpus=64"}}, expect="reject", match="256 cores"),
           dict(name="unlisted queue", job={"queue": "long", "Resource_List": {"walltime": "100:00:00"}}, expect="accept")],
    caveats=["Keep the LIMITS table in step with the tables in your queuejob hooks, or generate both from one file."],
    keywords=["pbs qmove bypass limits", "pbs movejob hook limits", "pbs queue limits after move", "pbs resources_max qmove"],
    related=["restrict-qmove-destinations", "cap-walltime-by-queue", "cap-total-cores-per-job"],
),
dict(
    slug="route-interactive-jobs",
    title="Route interactive PBS jobs to the interactive queue",
    description="PBS queuejob hook that moves qsub -I sessions into the interactive queue and rejects batch jobs there, keeping interactive nodes responsive.",
    event="queuejob", category="queue-routing",
    summary="Interactive sessions need to start within seconds, which only works on a small pool kept free of batch work. This hook steers qsub -I there and keeps batch jobs out.",
    how=["Detects interactive jobs from the interactive attribute.",
         "Moves an interactive job that named no queue into INTERACTIVE_QUEUE.",
         "Rejects batch jobs submitted to INTERACTIVE_QUEUE, and interactive jobs in queues that do not allow them."],
    config=[("INTERACTIVE_QUEUE", "interactive", "Queue for qsub -I sessions."),
            ("ALSO_ALLOWED", ["debug", "interactive-gpu"], "Other queues where interactive jobs are accepted.")],
    body=QN + '''
def main(e):
    job = e.job
    queue = _qname(job)
    if job.interactive:
        if not queue:
            dest = pbs.server().queue(INTERACTIVE_QUEUE)
            if dest is None:
                e.reject("queue '%s' does not exist." % INTERACTIVE_QUEUE)
            job.queue = dest
        elif queue != INTERACTIVE_QUEUE and queue not in ALSO_ALLOWED:
            e.reject("Interactive jobs are not accepted in queue '%s'. Use "
                     "qsub -I -q %s." % (queue, INTERACTIVE_QUEUE))
    elif queue == INTERACTIVE_QUEUE:
        e.reject("Queue '%s' is for interactive sessions (qsub -I) only."
                 % INTERACTIVE_QUEUE)
    e.accept()
''',
    tests=[dict(name="batch default", job={}, expect="accept"),
           dict(name="interactive routed", job={"interactive": 1}, server={"queues": [{"name": "interactive"}]}, expect="accept", check=["str(job.queue) == 'interactive'"]),
           dict(name="interactive wrong queue", job={"interactive": 1, "queue": "long"}, expect="reject", match="qsub -I -q interactive"),
           dict(name="batch in interactive", job={"queue": "interactive"}, expect="reject", match="only")],
    keywords=["pbs interactive queue", "pbs qsub -I routing", "pbs interactive jobs wait", "pbs block batch in interactive queue"],
    related=["cap-interactive-walltime", "limit-interactive-sessions-per-user", "route-gpu-jobs-to-gpu-queue"],
),
]
