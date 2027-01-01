NV = "@slurm.NO_VAL"
NV16 = "@slurm.NO_VAL16"
INF = "@slurm.INFINITE"
SH = "#!/bin/bash\nhostname\n"
NOW = 1798819200  # Fri 2027-01-01 16:00 UTC

J("block-ld-preload", "Reject batch jobs submitted with LD_PRELOAD set", "environment",
  """Reject sbatch submissions whose environment carries LD_PRELOAD. The variable follows the job
  into every process on the compute node and is a classic way to break MPI or hide activity.""",
  """
  local env = job_desc.environment
  if env ~= nil and env.LD_PRELOAD ~= nil and env.LD_PRELOAD ~= "" then
    return reject("LD_PRELOAD is set in your environment (%s). Unset it before submitting, or set it inside the job script.", env.LD_PRELOAD)
  end
  """,
  tests=[({"script": SH, "environment": {"LD_PRELOAD": "/home/a/lib.so"}}, "ERROR"), ({"script": SH, "environment": {"PATH": "/bin"}}, "OK"), ({}, "OK")],
  caveats=["job_desc.environment exists only for sbatch jobs. salloc and srun sessions are not checked."])

J("default-omp-num-threads", "Set OMP_NUM_THREADS from --cpus-per-task", "environment",
  """Set OMP_NUM_THREADS in the batch environment to the job's CPUs per task when the user has not
  set it. Threaded codes otherwise start one thread per core on the node and oversubscribe.""",
  """
  local env = job_desc.environment
  if env == nil or env.OMP_NUM_THREADS ~= nil then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  env.OMP_NUM_THREADS = string.format("%d", cpt)
  """,
  tests=[({"script": SH, "environment": {"PATH": "/bin"}, "cpus_per_task": 8}, "OK", {"environment": {"OMP_NUM_THREADS": "8"}}),
         ({"script": SH, "environment": {"PATH": "/bin"}}, "OK", {"environment": {"OMP_NUM_THREADS": "1"}}),
         ({"script": SH, "environment": {"OMP_NUM_THREADS": "4"}, "cpus_per_task": 8}, "OK", {"environment": {"OMP_NUM_THREADS": "4"}}), ({}, "OK")],
  caveats=["A script that sets the variable itself still wins, which is what you want."])

J("warn-conda-base-env", "Warn when a job is submitted from conda base", "environment",
  """Tell users who submit with the conda base environment active that it will be inherited by the
  job, which commonly shadows site MPI and compiler modules.""",
  """
  local env = job_desc.environment
  if env ~= nil and env.CONDA_DEFAULT_ENV == "base" then
    note("You submitted with conda 'base' active. The job inherits it and it can override site modules. Activate the environment you need inside the script.")
  end
  """,
  tests=[({"script": SH, "environment": {"CONDA_DEFAULT_ENV": "base"}}, "OK", None, {"msg": "conda"}), ({"script": SH, "environment": {"CONDA_DEFAULT_ENV": "proj"}}, "OK"), ({}, "OK")])

J("inject-site-environment", "Add site variables to every batch job", "environment",
  """Add a fixed set of site variables, such as the cluster name and scratch root, to the
  environment of every batch job so portable scripts can rely on them.""",
  """
  local env = job_desc.environment
  if env == nil then return slurm.SUCCESS end
  for name, value in pairs(SITE_VARS) do
    if env[name] == nil then env[name] = value end
  end
  """,
  cfg='SITE_VARS = { SITE_CLUSTER = "hpc1", SITE_SCRATCH = "/scratch", SITE_HELP = "hpc-help@example.org" }',
  tests=[({"script": SH, "environment": {"PATH": "/bin"}}, "OK", {"environment": {"SITE_CLUSTER": "hpc1", "SITE_SCRATCH": "/scratch"}}),
         ({"script": SH, "environment": {"SITE_SCRATCH": "/mine"}}, "OK", {"environment": {"SITE_SCRATCH": "/mine"}}), ({}, "OK")])

J("warn-huge-environment", "Warn about very large submission environments", "environment",
  """Flag batch jobs submitted with an unusually large environment. The whole environment is stored
  with the job, and megabyte-sized ones slow the controller and hit message size limits.""",
  """
  if job_desc.environment == nil then return slurm.SUCCESS end
  local script = job_desc.script or ""
  local count = 0
  for _ in script:gmatch("\\n") do count = count + 1 end
  local env = job_desc.environment
  local modules = env.LOADEDMODULES or ""
  local loaded = 0
  for _ in modules:gmatch("[^:]+") do loaded = loaded + 1 end
  if loaded > MAX_MODULES or #(env.PATH or "") > MAX_PATH_LENGTH then
    note("Your environment is very large (%d modules loaded, PATH %d characters). Consider 'module purge' and loading what you need in the script.",
         loaded, #(env.PATH or ""))
  end
  """,
  cfg="""
  MAX_MODULES = 40
  MAX_PATH_LENGTH = 8000
  """,
  tests=[({"script": SH, "environment": {"LOADEDMODULES": ":".join("m%d/1" % i for i in range(60))}}, "OK", None, {"msg": "very large"}),
         ({"script": SH, "environment": {"PATH": "/bin", "LOADEDMODULES": "gcc/13"}}, "OK"), ({}, "OK")],
  caveats=["The Lua interface cannot iterate over the environment, so the script samples PATH and LOADEDMODULES as indicators."])

J("warn-deprecated-modules", "Warn when deprecated modules are loaded at submit", "environment",
  """Check the modules loaded in the submitting shell against a list of deprecated ones and tell
  the user what to move to, before the old module is removed.""",
  """
  local env = job_desc.environment
  local loaded = env and env.LOADEDMODULES
  if loaded == nil then return slurm.SUCCESS end
  for module in loaded:gmatch("[^:]+") do
    local replacement = DEPRECATED[module]
    if replacement then
      note("Module %s is deprecated and will be removed. Switch to %s.", module, replacement)
    end
  end
  """,
  cfg='DEPRECATED = { ["openmpi/3.1"] = "openmpi/5.0", ["gcc/8.5"] = "gcc/13.2" } -- old -> replacement',
  tests=[({"script": SH, "environment": {"LOADEDMODULES": "gcc/8.5:openmpi/5.0"}}, "OK", None, {"msg": "gcc/13.2"}),
         ({"script": SH, "environment": {"LOADEDMODULES": "gcc/13.2"}}, "OK"), ({}, "OK")])

J("warn-secrets-in-environment", "Warn about credentials in the submission environment", "environment",
  """Warn when well-known credential variables are present in the environment of a batch job. They
  are copied into the controller's job state, where they outlive the shell that set them.""",
  """
  local env = job_desc.environment
  if env == nil then return slurm.SUCCESS end
  for _, name in ipairs(SENSITIVE) do
    if env[name] ~= nil and env[name] ~= "" then
      note("%s is set in your environment and was copied into this job. Prefer reading credentials from a protected file inside the job.", name)
    end
  end
  """,
  cfg='SENSITIVE = { "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "HF_TOKEN", "WANDB_API_KEY", "OPENAI_API_KEY" }',
  tests=[({"script": SH, "environment": {"HF_TOKEN": "hf_abc"}}, "OK", None, {"msg": "HF_TOKEN"}), ({"script": SH, "environment": {"PATH": "/bin"}}, "OK"), ({}, "OK")])

J("default-python-unbuffered", "Set PYTHONUNBUFFERED for batch jobs", "environment",
  """Set PYTHONUNBUFFERED=1 in batch environments that do not define it, so Python output reaches
  the job log as it is printed instead of when the buffer fills or the job dies.""",
  """
  local env = job_desc.environment
  if env ~= nil and env.PYTHONUNBUFFERED == nil then env.PYTHONUNBUFFERED = "1" end
  """,
  tests=[({"script": SH, "environment": {"PATH": "/bin"}}, "OK", {"environment": {"PYTHONUNBUFFERED": "1"}}),
         ({"script": SH, "environment": {"PYTHONUNBUFFERED": "0"}}, "OK", {"environment": {"PYTHONUNBUFFERED": "0"}}), ({}, "OK")])

J("warn-home-mismatch", "Warn when HOME does not match the submitting user", "environment",
  """Flag batch jobs whose HOME variable points at another user's home directory, the usual sign of
  a submission made through su or sudo without a clean environment.""",
  """
  local env, user = job_desc.environment, job_desc.user_name
  if env == nil or user == nil or env.HOME == nil then return slurm.SUCCESS end
  local owner = env.HOME:match("^/home/([^/]+)")
  if owner and owner ~= user then
    note("HOME is %s but the job runs as %s. Submit from a clean login shell (su - %s) to avoid permission errors.", env.HOME, user, user)
  end
  """,
  tests=[({"script": SH, "user_name": "alice", "environment": {"HOME": "/home/bob"}}, "OK", None, {"msg": "clean login shell"}),
         ({"script": SH, "user_name": "alice", "environment": {"HOME": "/home/alice"}}, "OK"), ({}, "OK")])

J("default-apptainer-cache-dir", "Point the Apptainer cache at scratch", "environment",
  """Set APPTAINER_CACHEDIR for batch jobs that do not define it, so container layers are cached on
  scratch instead of filling the user's home quota.""",
  """
  local env, user = job_desc.environment, job_desc.user_name
  if env == nil or user == nil or env.APPTAINER_CACHEDIR ~= nil then return slurm.SUCCESS end
  env.APPTAINER_CACHEDIR = CACHE_ROOT .. "/" .. user .. "/.apptainer"
  """,
  cfg='CACHE_ROOT = "/scratch"',
  tests=[({"script": SH, "user_name": "alice", "environment": {"PATH": "/bin"}}, "OK", {"environment": {"APPTAINER_CACHEDIR": "/scratch/alice/.apptainer"}}),
         ({"script": SH, "user_name": "alice", "environment": {"APPTAINER_CACHEDIR": "/x"}}, "OK", {"environment": {"APPTAINER_CACHEDIR": "/x"}}), ({}, "OK")])

J("set-thread-library-limits", "Cap BLAS and MKL threads to the job's CPUs", "environment",
  """Set MKL_NUM_THREADS, OPENBLAS_NUM_THREADS and NUMEXPR_NUM_THREADS to the CPUs per task when
  they are unset. NumPy and R jobs otherwise spawn a thread for every core on the node.""",
  """
  local env = job_desc.environment
  if env == nil then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  local value = string.format("%d", cpt)
  for _, name in ipairs(VARS) do
    if env[name] == nil then env[name] = value end
  end
  """,
  cfg='VARS = { "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS" }',
  tests=[({"script": SH, "environment": {"PATH": "/bin"}, "cpus_per_task": 4}, "OK", {"environment": {"MKL_NUM_THREADS": "4", "OPENBLAS_NUM_THREADS": "4"}}),
         ({"script": SH, "environment": {"MKL_NUM_THREADS": "2"}}, "OK", {"environment": {"MKL_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "1"}}), ({}, "OK")])

# ------------------------------------------------------------- users, access
J("deny-user-list", "Reject submissions from users in a deny file", "users-access",
  """Refuse jobs from users listed in a local file. Blocking someone takes effect at the next
  submission, with no accounting change and no reconfigure.""",
  """
  local denied = read_list(DENY_FILE)
  if denied and denied[job_desc.user_name or ""] then
    slurm.log_info("job_submit: denied submission from %s", job_desc.user_name)
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "Your access to the batch system is suspended. %s", CONTACT)
  end
  """,
  cfg="""
  DENY_FILE = "/etc/slurm/deny_users" -- one user name per line, # for comments
  CONTACT = "Contact hpc-help@example.org."
  """,
  tests=[({"user_name": "mallory"}, "ESLURM_ACCESS_DENIED", None, {"files": {"/etc/slurm/deny_users": "mallory\n"}}),
         ({"user_name": "alice"}, "OK", None, {"files": {"/etc/slurm/deny_users": "mallory\n"}}), ({"user_name": "alice"}, "OK")],
  caveats=["The file is read on every submission, in the controller. Keep it short and on local disk."])

J("allow-user-list", "Accept submissions only from an allow list", "users-access",
  """Accept jobs only from users named in a local file, for early-access periods and acceptance
  testing. A missing file fails open and logs an error so a typo does not lock everyone out.""",
  """
  if uid == 0 then return slurm.SUCCESS end
  local allowed = read_list(ALLOW_FILE)
  if allowed == nil then
    slurm.log_error("job_submit: %s is missing; allowing all submissions", ALLOW_FILE)
    return slurm.SUCCESS
  end
  if not allowed[job_desc.user_name or ""] then
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "The cluster is open to early-access users only for now.")
  end
  """,
  cfg='ALLOW_FILE = "/etc/slurm/allow_users"',
  tests=[({"user_name": "alice"}, "OK", None, {"files": {"/etc/slurm/allow_users": "alice\n"}}),
         ({"user_name": "bob"}, "ESLURM_ACCESS_DENIED", None, {"files": {"/etc/slurm/allow_users": "alice\n"}}),
         ({"user_name": "bob"}, "OK"), ({"user_name": "root"}, "OK", None, {"uid": 0, "files": {"/etc/slurm/allow_users": "alice\n"}})])

J("restrict-submit-hosts", "Accept jobs only from approved submit hosts", "users-access",
  """Reject submissions that do not come from a login node, matched by host name pattern. Stops
  jobs being launched from personal workstations that happen to have a slurm.conf.""",
  """
  local host = job_desc.alloc_node
  if host == nil then return slurm.SUCCESS end
  for _, pattern in ipairs(ALLOWED_HOSTS) do
    if host:match(pattern) then return slurm.SUCCESS end
  end
  return reject_with(slurm.ESLURM_ACCESS_DENIED, "Jobs must be submitted from a login node, not from %s.", host)
  """,
  cfg='ALLOWED_HOSTS = { "^login%d+", "^node%d+", "^ood%-" } -- Lua patterns; include compute nodes if jobs may submit jobs',
  tests=[({"alloc_node": "desktop-17"}, "ESLURM_ACCESS_DENIED"), ({"alloc_node": "login02"}, "OK"), ({"alloc_node": "node033"}, "OK")],
  caveats=["alloc_node is reported by the client. Treat this as hygiene; real enforcement belongs in the network and munge key distribution."])

J("block-root-jobs", "Block jobs submitted as root", "users-access",
  """Reject jobs that would run as root unless they come from a listed partition. Protects against
  an administrator accidentally running a test job with full privileges on compute nodes.""",
  """
  if job_desc.user_id ~= 0 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if ROOT_OK[name] then return slurm.SUCCESS end
  end
  return reject("Root jobs are only accepted in: %s. Submit as yourself.", ROOT_OK_NAMES)
  """,
  cfg="""
  ROOT_OK = { debug = true } -- partitions where root may run jobs
  ROOT_OK_NAMES = "debug"
  """,
  tests=[({"user_id": 0}, "ERROR"), ({"user_id": 0, "partition": "debug"}, "OK"), ({"user_id": 1000}, "OK")])

J("block-system-uids", "Block jobs from system accounts", "users-access",
  """Reject jobs from low-numbered system uids such as daemons and service accounts. A compromised
  service account should not be able to reach the compute nodes through the scheduler.""",
  """
  local id = job_desc.user_id
  if id ~= 0 and id < MIN_UID and not ALLOWED[id] then
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "System accounts cannot submit jobs.")
  end
  """,
  cfg="""
  MIN_UID = 1000 -- first uid of real users
  ALLOWED = { [450] = true } -- service uids that do run jobs (e.g. a CI account)
  """,
  tests=[({"user_id": 48}, "ESLURM_ACCESS_DENIED"), ({"user_id": 450}, "OK"), ({"user_id": 1000}, "OK"), ({"user_id": 0}, "OK")])

J("rate-limit-submissions", "Rate-limit job submissions per user", "users-access",
  """Limit each user to a number of submissions per time window, counted in the plugin's memory.
  Slows down runaway submit loops before they bury the controller.""",
  """
  local now = os.time()
  local id = job_desc.user_id
  local entry = seen[id]
  if entry == nil or now - entry.start >= WINDOW_SECONDS then
    entry = { start = now, count = 0 }
    seen[id] = entry
  end
  entry.count = entry.count + 1
  if id ~= 0 and entry.count > MAX_SUBMITS then
    return reject_with(slurm.ESLURM_SUBMISSIONS_DISABLED,
                       "Too many submissions: more than %d in %d seconds. Use a job array, or wait a moment.", MAX_SUBMITS, WINDOW_SECONDS)
  end
  """,
  cfg="""
  MAX_SUBMITS = 60 -- submissions allowed per window, per user
  WINDOW_SECONDS = 60
  """,
  pre="local seen = {} -- uid -> { start, count }; lives as long as the script stays loaded",
  tests=[({}, "OK"), ({}, "ESLURM_SUBMISSIONS_DISABLED", None, {"calls": 61}), ({}, "OK", None, {"calls": 60}), ({}, "OK", None, {"calls": 100, "tick": 2})],
  caveats=["Counters reset when slurmctld restarts or the script is reloaded.",
           "Each task of an array counts once, so arrays are the way around the limit, which is the point."])

J("cap-queued-jobs-per-user", "Cap pending and running jobs per user", "users-access",
  """Reject a submission when the user already has more than a set number of jobs in the queue,
  counted from the controller's job table. A plugin-side stand-in for MaxSubmitJobs.""",
  """
  local mine = 0
  for _, job in pairs(slurm.jobs) do
    if job.user_id == job_desc.user_id then mine = mine + 1 end
  end
  if mine >= MAX_JOBS and uid ~= 0 then
    return reject("You already have %d jobs in the queue; the limit is %d.", mine, MAX_JOBS)
  end
  """,
  cfg="MAX_JOBS = 1000",
  tests=[({}, "ERROR", None, {"jobs": {i: {"job_id": i, "user_id": 1000} for i in range(1, 1002)}}),
         ({}, "OK", None, {"jobs": {1: {"job_id": 1, "user_id": 1000}, 2: {"job_id": 2, "user_id": 7}}})],
  caveats=["Walking slurm.jobs on every submission is slow on busy controllers. Prefer MaxSubmitJobs on the association or QOS when accounting is available."])

J("require-training-for-partition", "Require training before using a partition", "users-access",
  """Let only users listed in a file submit to selected partitions, for example after they have
  completed GPU onboarding. Everyone else gets a link to the course.""",
  """
  local trained
  for _, name in ipairs(partitions_of(job_desc)) do
    if GATED[name] then
      trained = trained or read_list(TRAINED_FILE) or {}
      if not trained[job_desc.user_name or ""] then
        return reject("Partition %s needs a short onboarding first: %s", name, COURSE_URL)
      end
    end
  end
  """,
  cfg="""
  GATED = { gpu = true }
  TRAINED_FILE = "/etc/slurm/gpu_trained_users"
  COURSE_URL = "https://hpc.example.org/gpu-onboarding"
  """,
  tests=[({"partition": "gpu", "user_name": "alice"}, "OK", None, {"files": {"/etc/slurm/gpu_trained_users": "alice\n"}}),
         ({"partition": "gpu", "user_name": "bob"}, "ERROR", None, {"files": {"/etc/slurm/gpu_trained_users": "alice\n"}}),
         ({"partition": "batch", "user_name": "bob"}, "OK")])

J("block-users-over-quota", "Reject jobs from users over their storage quota", "users-access",
  """Refuse submissions from users named in an over-quota file that a nightly storage report
  writes. Jobs from a full account fail on the first write and leave half-written output.""",
  """
  local over = read_list(OVER_QUOTA_FILE)
  if over and over[job_desc.user_name or ""] then
    return reject("You are over your storage quota, so new jobs would fail when they write output. Free some space and try again (check with: %s).", QUOTA_COMMAND)
  end
  """,
  cfg="""
  OVER_QUOTA_FILE = "/var/lib/slurm/over_quota_users" -- written by your quota report
  QUOTA_COMMAND = "myquota"
  """,
  tests=[({"user_name": "alice"}, "ERROR", None, {"files": {"/var/lib/slurm/over_quota_users": "alice\n"}}), ({"user_name": "bob"}, "OK", None, {"files": {"/var/lib/slurm/over_quota_users": "alice\n"}}), ({}, "OK")])

J("restrict-partition-to-gids", "Restrict partitions by primary group id", "users-access",
  """Allow submissions to selected partitions only from users whose primary group is listed. Works
  without AllowGroups, which needs group membership resolved on the controller.""",
  """
  for _, name in ipairs(partitions_of(job_desc)) do
    local allowed = GIDS[name]
    if allowed and not allowed[job_desc.group_id] and uid ~= 0 then
      return reject_with(slurm.ESLURM_ACCESS_DENIED, "Partition %s is restricted to its owner group.", name)
    end
  end
  """,
  cfg="GIDS = { bigmem = { [2001] = true, [2002] = true } } -- partition -> allowed primary gids",
  tests=[({"partition": "bigmem", "group_id": 1000}, "ESLURM_ACCESS_DENIED"), ({"partition": "bigmem", "group_id": 2001}, "OK"), ({"partition": "batch", "group_id": 1000}, "OK")],
  caveats=["Only the primary group sent with the job is checked, not supplementary groups."])

J("confine-guest-accounts", "Confine guest users to one partition", "users-access",
  """Force jobs from guest or workshop logins, recognized by user name pattern, into a single
  partition with small limits regardless of what they request.""",
  """
  local user = job_desc.user_name or ""
  if not user:match(GUEST_PATTERN) then return slurm.SUCCESS end
  job_desc.partition = GUEST_PARTITION
  if job_desc.time_limit == slurm.NO_VAL or job_desc.time_limit > MAX_MINUTES then
    job_desc.time_limit = MAX_MINUTES
  end
  """,
  cfg="""
  GUEST_PATTERN = "^guest%d+$"
  GUEST_PARTITION = "debug"
  MAX_MINUTES = 30
  """,
  tests=[({"user_name": "guest07", "partition": "gpu", "time_limit": 600}, "OK", {"partition": "debug", "time_limit": 30}),
         ({"user_name": "guest07"}, "OK", {"partition": "debug", "time_limit": 30}), ({"user_name": "alice", "partition": "gpu"}, "OK", {"partition": "gpu"})])

J("cap-cpus-for-listed-users", "Apply per-user CPU caps from a table", "users-access",
  """Limit CPUs per job for individual users named in a table. A quick fix while an association
  limit is being arranged, or for sites without accounting enforcement.""",
  """
  local cap = CAPS[job_desc.user_name or ""]
  if cap and cpu_count(job_desc) > cap then
    return reject("Your jobs are currently limited to %d CPUs each.", cap)
  end
  """,
  cfg="CAPS = { bob = 16, carol = 64 } -- user name -> CPUs per job",
  tests=[({"user_name": "bob", "num_tasks": 32}, "ERROR"), ({"user_name": "bob", "num_tasks": 16}, "OK"), ({"user_name": "alice", "num_tasks": 999}, "OK")])

J("block-job-submission-from-jobs", "Block sbatch from inside running jobs", "users-access",
  """Reject batch submissions made from compute nodes. Prevents fork-bomb style workflows where
  every job submits several more.""",
  """
  local host = job_desc.alloc_node
  if is_batch(job_desc) and host ~= nil and host:match(COMPUTE_PATTERN) and not EXEMPT[job_desc.user_name or ""] then
    return reject("Jobs cannot submit other jobs on this cluster (submitted from %s). Use dependencies or arrays from the login node.", host)
  end
  """,
  cfg="""
  COMPUTE_PATTERN = "^node%d+"
  EXEMPT = { workflow = true } -- service users whose workflow engine needs it
  """,
  tests=[({"alloc_node": "node044", "script": SH}, "ERROR"), ({"alloc_node": "login01", "script": SH}, "OK"),
         ({"alloc_node": "node044", "script": SH, "user_name": "workflow"}, "OK"), ({"alloc_node": "node044"}, "OK")])

# ---------------------------------------------------------- maintenance, time
J("block-submissions-flag-file", "Close the queue with a flag file", "maintenance",
  """Reject all user submissions while a flag file exists, showing the file's contents as the
  reason. Touch the file to close the queue and delete it to reopen; nothing else changes.""",
  """
  if uid == 0 then return slurm.SUCCESS end
  local fh = io.open(FLAG_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local reason = fh:read("*l")
  fh:close()
  if reason == nil or reason == "" then reason = DEFAULT_REASON end
  return reject_with(slurm.ESLURM_SUBMISSIONS_DISABLED, "%s", reason)
  """,
  cfg="""
  FLAG_FILE = "/etc/slurm/queue_closed"
  DEFAULT_REASON = "Job submission is temporarily closed for maintenance."
  """,
  tests=[({}, "ESLURM_SUBMISSIONS_DISABLED", None, {"msg": "Storage upgrade until 18:00", "files": {"/etc/slurm/queue_closed": "Storage upgrade until 18:00\n"}}),
         ({}, "ESLURM_SUBMISSIONS_DISABLED", None, {"msg": "temporarily closed", "files": {"/etc/slurm/queue_closed": ""}}),
         ({}, "OK"), ({}, "OK", None, {"uid": 0, "files": {"/etc/slurm/queue_closed": "x"}})])

J("hold-submissions-flag-file", "Accept but hold jobs while a flag file exists", "maintenance",
  """While a flag file exists, accept submissions but place them on hold. Workflows keep
  submitting, nothing starts, and an administrator releases the backlog afterwards.""",
  """
  local fh = io.open(FLAG_FILE, "r")
  if fh == nil or uid == 0 then
    if fh then fh:close() end
    return slurm.SUCCESS
  end
  fh:close()
  hold(job_desc)
  note("The cluster is in maintenance. Your job was accepted and is on hold; it will be released when maintenance ends.")
  """,
  cfg='FLAG_FILE = "/etc/slurm/hold_new_jobs"',
  tests=[({}, "OK", {"priority": 0}, {"files": {"/etc/slurm/hold_new_jobs": ""}}), ({}, "OK", {"priority": "@unset"})],
  caveats=["Jobs held this way carry an administrator hold. Release them with: scontrol release <jobids>."])

J("defer-partition-to-night", "Defer jobs in a night partition until evening", "maintenance",
  """Set a start time of this evening on jobs submitted to the night partition during the day, so
  cheap off-peak work waits for the off-peak window without a separate reservation.""",
  """
  if not in_partition(job_desc, NIGHT_PARTITION) then return slurm.SUCCESS end
  local now = os.time()
  local clock = os.date("*t", now)
  if clock.hour >= DAY_START and clock.hour < NIGHT_START and (job_desc.begin_time == nil or job_desc.begin_time == 0) then
    clock.hour, clock.min, clock.sec = NIGHT_START, 0, 0
    job_desc.begin_time = os.time(clock)
    note("Jobs in partition %s start after %d:00. Yours is scheduled for tonight.", NIGHT_PARTITION, NIGHT_START)
  end
  """,
  cfg="""
  NIGHT_PARTITION = "long"
  DAY_START = 7 -- hour of day, controller local time
  NIGHT_START = 20
  """,
  tests=[({"partition": "long"}, "OK", {"begin_time": NOW + 4 * 3600}), ({"partition": "batch"}, "OK", {"begin_time": "@unset"}),
         ({"partition": "long"}, "OK", {"begin_time": "@unset"}, {"now": NOW + 6 * 3600})],
  caveats=["Hours are in the controller's local time zone. The test cases assume UTC."])

J("defer-large-jobs-to-night", "Start large jobs only outside working hours", "maintenance",
  """Defer jobs above a CPU threshold to the evening when they are submitted during the working
  day, keeping daytime capacity for short interactive and test work.""",
  """
  if cpu_count(job_desc) < LARGE_CPUS then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local weekday = clock.wday >= 2 and clock.wday <= 6
  if weekday and clock.hour >= DAY_START and clock.hour < DAY_END and (job_desc.begin_time == nil or job_desc.begin_time == 0) then
    clock.hour, clock.min, clock.sec = DAY_END, 0, 0
    job_desc.begin_time = os.time(clock)
    note("Jobs of %d CPUs or more start after %d:00 on weekdays.", LARGE_CPUS, DAY_END)
  end
  """,
  cfg="""
  LARGE_CPUS = 512
  DAY_START = 8
  DAY_END = 18
  """,
  tests=[({"num_tasks": 1024}, "OK", {"begin_time": NOW + 2 * 3600}), ({"num_tasks": 8}, "OK", {"begin_time": "@unset"}),
         ({"num_tasks": 1024}, "OK", {"begin_time": "@unset"}, {"now": NOW + 86400})])

J("daytime-time-cap", "Apply a shorter time cap during working hours", "maintenance",
  """Cap time limits more tightly for jobs submitted during weekday working hours in selected
  partitions, so daytime turnaround stays quick. Evening and weekend submissions are not affected.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or not in_partition(job_desc, PARTITION) then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local working = clock.wday >= 2 and clock.wday <= 6 and clock.hour >= DAY_START and clock.hour < DAY_END
  if working and (t == slurm.INFINITE or t > DAY_CAP_MINUTES) then
    return reject("Between %d:00 and %d:00 on weekdays, jobs in %s are limited to %d minutes.", DAY_START, DAY_END, PARTITION, DAY_CAP_MINUTES)
  end
  """,
  cfg="""
  PARTITION = "debug"
  DAY_START = 8
  DAY_END = 18
  DAY_CAP_MINUTES = 15
  """,
  tests=[({"partition": "debug", "time_limit": 30}, "ERROR"), ({"partition": "debug", "time_limit": 10}, "OK"),
         ({"partition": "debug", "time_limit": 30}, "OK", None, {"now": NOW + 86400}), ({"partition": "batch", "time_limit": 300}, "OK")])

J("clamp-time-to-shutdown", "Shorten jobs to finish before a planned shutdown", "maintenance",
  """Reduce time limits so jobs end before a planned shutdown time set in the script, and tell the
  user. Jobs that cannot get a useful amount of time are rejected instead.""",
  """
  local remaining = math.floor((os.time(SHUTDOWN) - os.time()) / 60)
  local t = job_desc.time_limit
  if remaining <= 0 or remaining > 60 * 24 * 60 then return slurm.SUCCESS end
  if remaining < MIN_USEFUL_MINUTES then
    return reject("The cluster shuts down at %s. Please submit after it returns.", os.date("%Y-%m-%d %H:%M", os.time(SHUTDOWN)))
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > remaining then
    job_desc.time_limit = remaining
    note("The cluster shuts down at %s; time limit set to %d minutes so the job can run before then.",
         os.date("%Y-%m-%d %H:%M", os.time(SHUTDOWN)), remaining)
  end
  """,
  cfg="""
  SHUTDOWN = { year = 2027, month = 1, day = 2, hour = 6, min = 0 } -- controller local time
  MIN_USEFUL_MINUTES = 30
  """,
  tests=[({"time_limit": 5000}, "OK", {"time_limit": 840}), ({"time_limit": 60}, "OK", {"time_limit": 60}), ({}, "OK", {"time_limit": 840}),
         ({"time_limit": 60}, "ERROR", None, {"now": NOW + 13 * 3600 + 45 * 60}), ({"time_limit": 5000}, "OK", {"time_limit": 5000}, {"now": NOW + 86400 * 3})],
  caveats=["Remember to remove or update the script after the shutdown. A maintenance reservation does this without a plugin and is usually the better tool."])

J("show-notice-from-file", "Show a site notice on every submission", "maintenance",
  """Print the contents of a small text file to each submitting user. A direct way to announce an
  upcoming outage or policy change to the people who are actually using the cluster.""",
  """
  local fh = io.open(NOTICE_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local shown = 0
  for line in fh:lines() do
    if line:match("%S") and shown < MAX_LINES then
      note("%s", line)
      shown = shown + 1
    end
  end
  fh:close()
  """,
  cfg="""
  NOTICE_FILE = "/etc/slurm/submit_notice"
  MAX_LINES = 3 -- keep it short; people stop reading
  """,
  tests=[({}, "OK", None, {"msg": "Scratch purge on 15 Jan", "files": {"/etc/slurm/submit_notice": "Scratch purge on 15 Jan.\nSee https://hpc.example.org/news\n"}}), ({}, "OK")])

J("close-partition-on-date", "Stop accepting jobs in a partition after a date", "maintenance",
  """Reject submissions to partitions that are being retired once their closing date has passed,
  and warn during the run-up. Jobs already queued are not touched.""",
  """
  local today = os.date("%Y-%m-%d")
  for _, name in ipairs(partitions_of(job_desc)) do
    local closes = CLOSING[name]
    if closes then
      if today > closes then
        return reject("Partition %s was retired on %s. Use %s instead.", name, closes, REPLACEMENT)
      end
      note("Partition %s will be retired on %s. Please move to %s.", name, closes, REPLACEMENT)
    end
  end
  """,
  cfg="""
  CLOSING = { long = "2027-01-31" } -- partition -> last day it accepts jobs
  REPLACEMENT = "batch"
  """,
  tests=[({"partition": "long"}, "OK", None, {"msg": "will be retired"}), ({"partition": "long"}, "ERROR", None, {"now": NOW + 40 * 86400}), ({"partition": "batch"}, "OK")])

J("restrict-account-to-hours", "Limit an account to set hours of the day", "maintenance",
  """Accept jobs from selected accounts only during a daily window, such as a teaching account that
  should run during lab sessions and not compete with research overnight.""",
  """
  local window = HOURS[job_desc.account or job_desc.default_account or ""]
  if window == nil then return slurm.SUCCESS end
  local hour = tonumber(os.date("%H"))
  if hour < window[1] or hour >= window[2] then
    return reject("Account %s can submit between %d:00 and %d:00.", job_desc.account or job_desc.default_account, window[1], window[2])
  end
  """,
  cfg="HOURS = { teaching = { 9, 17 } } -- account -> { first hour, hour it closes }",
  tests=[({"account": "teaching"}, "OK"), ({"account": "teaching"}, "ERROR", None, {"now": NOW + 5 * 3600}), ({"account": "physics"}, "OK", None, {"now": NOW + 5 * 3600})])

J("warn-allocation-period-end", "Remind users before the allocation period ends", "maintenance",
  """In the last days before usage counters reset, remind each submitter of the date so they are
  not surprised when priorities and remaining hours change overnight.""",
  """
  local days_left = math.floor((os.time(PERIOD_END) - os.time()) / 86400)
  if days_left >= 0 and days_left <= WARN_DAYS then
    note("The current allocation period ends in %d day(s). Unused hours do not carry over.", days_left)
  end
  """,
  cfg="""
  PERIOD_END = { year = 2027, month = 1, day = 8, hour = 0 }
  WARN_DAYS = 14
  """,
  tests=[({}, "OK", None, {"msg": "ends in 6 day"}), ({}, "OK", None, {"now": NOW - 40 * 86400})])

J("weekend-relaxed-time-cap", "Allow longer jobs at weekends", "maintenance",
  """Apply a normal time cap on weekdays and a longer one for jobs submitted from Friday evening to
  Sunday, when the machine is quieter and long runs disturb fewer people.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local weekend = clock.wday == 7 or clock.wday == 1 or (clock.wday == 6 and clock.hour >= FRIDAY_FROM_HOUR)
  local cap = weekend and WEEKEND_CAP or WEEKDAY_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Time limit is capped at %s %s.", fmt_time(cap), weekend and "this weekend" or "on weekdays (longer at weekends)")
  end
  """,
  cfg="""
  WEEKDAY_CAP = 1440 -- minutes
  WEEKEND_CAP = 3600
  FRIDAY_FROM_HOUR = 18
  """,
  tests=[({"time_limit": 3000}, "ERROR"), ({"time_limit": 3000}, "OK", None, {"now": NOW + 3 * 3600}), ({"time_limit": 3000}, "OK", None, {"now": NOW + 86400}),
         ({"time_limit": 4000}, "ERROR", None, {"now": NOW + 86400}), ({"time_limit": 600}, "OK")])

# --------------------------------------------------------------------- audit
J("log-every-submission", "Log one line per job submission", "audit",
  """Write a compact line to the slurmctld log for every submission: user, account, partition,
  size and time limit. Enough to answer who submitted what and when without accounting.""",
  """
  local t = job_desc.time_limit
  local limit = "unset"
  if t == slurm.INFINITE then limit = "unlimited" elseif t ~= slurm.NO_VAL then limit = string.format("%d", t) end
  slurm.log_info("job_submit: user=%s uid=%d account=%s partition=%s qos=%s cpus=%d nodes=%d time=%s name=%s host=%s batch=%s",
                 tostring(job_desc.user_name), uid, tostring(job_desc.account), tostring(job_desc.partition), tostring(job_desc.qos),
                 cpu_count(job_desc), node_count(job_desc), limit, tostring(job_desc.name), tostring(job_desc.alloc_node),
                 tostring(job_desc.script ~= nil))
  """,
  tests=[({"user_name": "alice", "time_limit": 60, "partition": "gpu"}, "OK", None, {"msg": "user=alice uid=1000 account=nil partition=gpu"}),
         ({"time_limit": INF}, "OK", None, {"msg": "time=unlimited"})])

J("log-job-modifications", "Log who changes which job fields", "audit",
  """Log every scontrol update that touches a job's time limit, partition, QOS, priority or nice,
  with the old and new values and the uid that made the change.""",
  """
  return slurm.SUCCESS
  """,
  mod="""
  local changes = {}
  local function changed(label, new, old)
    if new ~= nil and new ~= slurm.NO_VAL and new ~= old then
      changes[#changes + 1] = string.format("%s: %s -> %s", label, tostring(old), tostring(new))
    end
  end
  changed("partition", job_desc.partition, job_rec.partition)
  changed("qos", job_desc.qos, job_rec.qos)
  changed("account", job_desc.account, job_rec.account)
  if job_desc.time_limit ~= slurm.NO_VAL and job_desc.time_limit ~= job_rec.time_limit then
    changes[#changes + 1] = string.format("time_limit: %d -> %d", job_rec.time_limit or 0, job_desc.time_limit)
  end
  if job_desc.priority ~= slurm.NO_VAL then changes[#changes + 1] = string.format("priority set to %d", job_desc.priority) end
  if job_desc.nice ~= slurm.NO_VAL then changes[#changes + 1] = string.format("nice set to %d", job_desc.nice - slurm.NICE_OFFSET) end
  if #changes > 0 then
    slurm.log_info("job_modify: job=%d owner=%d by_uid=%d %s", job_rec.job_id, job_rec.user_id, modify_uid, table.concat(changes, "; "))
  end
  """,
  tests=[({"time_limit": 120, "partition": "long"}, "OK", None, {"rec": {"job_id": 77, "user_id": 1000, "partition": "batch", "time_limit": 60}, "uid": 0, "msg": "job=77 owner=1000 by_uid=0 partition: batch -> long; time_limit: 60 -> 120"}),
         ({}, "OK")])

J("tag-admin-comment-submit-host", "Record the submit host in the admin comment", "audit",
  """Store the submitting host and working directory in the job's admin comment, which is kept in
  accounting and cannot be edited by users. Useful when tracing where a workflow came from.""",
  """
  local tag = string.format("from=%s dir=%s", job_desc.alloc_node or "?", job_desc.work_dir or "?")
  if job_desc.admin_comment == nil then
    job_desc.admin_comment = tag
  else
    job_desc.admin_comment = job_desc.admin_comment .. " " .. tag
  end
  """,
  tests=[({"alloc_node": "login02", "work_dir": "/scratch/a"}, "OK", {"admin_comment": "from=login02 dir=/scratch/a"})],
  caveats=["Stored in the database only when AccountingStoreFlags includes job_comment (admin comment is saved with it in recent releases; check yours)."])

J("log-script-checksum", "Log a checksum of each batch script", "audit",
  """Compute a simple checksum of the batch script and log it with the job owner. Identical
  checksums across users or over time show who is running the same workflow.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local a, b = 1, 0
  local script = job_desc.script
  for i = 1, #script do
    a = (a + script:byte(i)) % 65521
    b = (b + a) % 65521
  end
  slurm.log_info("job_submit: user=%s script_bytes=%d adler32=%04x%04x", tostring(job_desc.user_name), #script, b, a)
  """,
  tests=[({"script": "Wikipedia", "user_name": "alice"}, "OK", None, {"msg": "adler32=11e60398"}), ({}, "OK")],
  caveats=["Adler-32 is a fingerprint for grouping, not a cryptographic hash.",
           "The loop is per byte; combine with a script size cap so a huge script cannot stall the controller."])

J("log-gpu-requests", "Log every GPU request", "audit",
  """Write a log line for each job that requests GPUs, with the model, count, account and time
  limit. Gives a demand record that is independent of what was eventually allocated.""",
  """
  local gpus = gpu_count(job_desc)
  if gpus > 0 then
    local t = job_desc.time_limit
    slurm.log_info("gpu_request: user=%s account=%s gpus=%d type=%s partition=%s time=%s",
                   tostring(job_desc.user_name), tostring(job_desc.account or job_desc.default_account), gpus,
                   gpu_type(job_desc) or "any", tostring(job_desc.partition),
                   (t == slurm.NO_VAL or t == slurm.INFINITE) and "none" or string.format("%d", t))
  end
  """,
  tests=[({"tres_per_job": "gres/gpu:a100:4", "time_limit": 60, "user_name": "alice"}, "OK", None, {"msg": "gpus=4 type=a100"}), ({}, "OK")])

J("record-original-request", "Keep the original request in the admin comment", "audit",
  """Save the time limit, partition and QOS the user actually asked for in the admin comment before
  other rules rewrite them. Place it first in a chain of scripts.""",
  """
  local t = job_desc.time_limit
  local requested = string.format("req:time=%s,part=%s,qos=%s",
                                  (t == slurm.NO_VAL) and "-" or (t == slurm.INFINITE and "inf" or string.format("%d", t)),
                                  job_desc.partition or "-", job_desc.qos or "-")
  job_desc.admin_comment = requested
  """,
  tests=[({"time_limit": 90, "partition": "gpu"}, "OK", {"admin_comment": "req:time=90,part=gpu,qos=-"}), ({}, "OK", {"admin_comment": "req:time=-,part=-,qos=-"})])

J("log-submissions-to-jsonl", "Append submissions to a JSON lines file", "audit",
  """Append one JSON object per submission to a local file for ingestion by a log shipper. Gives
  dashboards a submission stream without parsing slurmctld.log.""",
  """
  local function q(v)
    if v == nil then return "null" end
    return '"' .. tostring(v):gsub('[%c"\\\\]', "_") .. '"'
  end
  local fh = io.open(LOG_FILE, "a")
  if fh == nil then return slurm.SUCCESS end
  fh:write(string.format('{"ts":%d,"user":%s,"account":%s,"partition":%s,"qos":%s,"cpus":%d,"nodes":%d,"gpus":%d,"batch":%s}\\n',
                         os.time(), q(job_desc.user_name), q(job_desc.account), q(job_desc.partition), q(job_desc.qos),
                         cpu_count(job_desc), node_count(job_desc), gpu_count(job_desc), tostring(job_desc.script ~= nil)))
  fh:close()
  """,
  cfg='LOG_FILE = "/var/log/slurm/submissions.jsonl" -- local disk, rotated by logrotate',
  tests=[({"user_name": "alice", "partition": "gpu", "tres_per_job": "gres/gpu:2"}, "OK", None,
          {"wrote": {"/var/log/slurm/submissions.jsonl": '"user":"alice","account":null,"partition":"gpu","qos":null,"cpus":1,"nodes":1,"gpus":2,"batch":false}'}})],
  caveats=["A file write on every submission happens inside slurmctld. Keep the file on fast local disk and never on a network filesystem."])

J("log-large-requests", "Log unusually large job requests", "audit",
  """Log a warning line whenever a submission exceeds CPU, node or GPU thresholds, so operators see
  big requests arrive without watching the queue.""",
  """
  local cpus, nodes, gpus = cpu_count(job_desc), node_count(job_desc), gpu_count(job_desc)
  if cpus >= BIG_CPUS or nodes >= BIG_NODES or gpus >= BIG_GPUS then
    slurm.log_info("job_submit: LARGE request user=%s cpus=%d nodes=%d gpus=%d partition=%s",
                   tostring(job_desc.user_name), cpus, nodes, gpus, tostring(job_desc.partition))
  end
  """,
  cfg="""
  BIG_CPUS = 2000
  BIG_NODES = 32
  BIG_GPUS = 8
  """,
  tests=[({"min_nodes": 64, "user_name": "alice"}, "OK", None, {"msg": "LARGE request user=alice cpus=1 nodes=64"}), ({}, "OK")])

J("submission-counters", "Count submissions per user and log totals", "audit",
  """Keep an in-memory count of submissions per user and write the totals to the log every so many
  submissions. A cheap view of who drives scheduler load.""",
  """
  local user = job_desc.user_name or tostring(uid)
  counts[user] = (counts[user] or 0) + 1
  total = total + 1
  if total % REPORT_EVERY == 0 then
    local rows = {}
    for name, n in pairs(counts) do rows[#rows + 1] = { name = name, n = n } end
    table.sort(rows, function(x, y) return x.n > y.n end)
    local top = {}
    for i = 1, math.min(TOP, #rows) do top[#top + 1] = rows[i].name .. "=" .. rows[i].n end
    slurm.log_info("job_submit: %d submissions since load; top: %s", total, table.concat(top, " "))
  end
  """,
  cfg="""
  REPORT_EVERY = 1000
  TOP = 5
  """,
  pre="local counts, total = {}, 0",
  tests=[({"user_name": "alice"}, "OK", None, {"calls": 1000, "msg": "1000 submissions since load; top: alice=1000"}), ({}, "OK")])

J("debug-dump-job-desc", "Dump the job request to the log for debugging", "audit",
  """Log the commonly used job_desc fields for submissions from selected users. A debugging aid for
  writing your own job_submit rules: see exactly what the plugin is handed.""",
  """
  if not TRACE_USERS[job_desc.user_name or ""] then return slurm.SUCCESS end
  for _, field in ipairs(FIELDS) do
    local value = job_desc[field]
    if type(value) == "number" then
      slurm.log_info("job_desc.%s = %.0f", field, value)
    elseif value ~= nil then
      slurm.log_info("job_desc.%s = %s", field, tostring(value))
    end
  end
  """,
  cfg="""
  TRACE_USERS = { alice = true } -- users whose submissions are dumped
  FIELDS = { "account", "partition", "qos", "time_limit", "time_min", "num_tasks", "cpus_per_task", "min_cpus",
             "min_nodes", "max_nodes", "ntasks_per_node", "min_mem_per_cpu", "min_mem_per_node", "tres_per_job",
             "tres_per_node", "tres_per_task", "features", "array_inx", "dependency", "reservation", "licenses",
             "shared", "requeue", "nice", "priority", "bitflags", "mail_type", "work_dir", "std_out", "alloc_node" }
  """,
  tests=[({"user_name": "alice", "partition": "gpu"}, "OK", None, {"msg": "job_desc.partition = gpu"}), ({"user_name": "bob"}, "OK")],
  caveats=["Numeric fields that are not set print as 4294967294 (NO_VAL) or 65534 (NO_VAL16). That is what the plugin really receives."])

J("stamp-policy-version", "Stamp the policy version on every job", "audit",
  """Append the version of your job_submit policy to each job's admin comment. When a rule changes,
  accounting shows exactly which jobs were admitted under which version.""",
  """
  local tag = "policy=" .. POLICY_VERSION
  if job_desc.admin_comment == nil then job_desc.admin_comment = tag
  elseif not job_desc.admin_comment:find(tag, 1, true) then job_desc.admin_comment = job_desc.admin_comment .. " " .. tag end
  """,
  cfg='POLICY_VERSION = "2027.01" -- bump whenever the rules change',
  tests=[({}, "OK", {"admin_comment": "policy=2027.01"}), ({"admin_comment": "x"}, "OK", {"admin_comment": "x policy=2027.01"})])

J("log-interactive-sessions", "Log interactive session requests", "audit",
  """Log each salloc or srun allocation request with its size and time limit, giving a record of
  interactive demand that batch-oriented reports usually miss.""",
  """
  if not is_batch(job_desc) then
    local t = job_desc.time_limit
    slurm.log_info("interactive_request: user=%s host=%s cpus=%d gpus=%d time=%s partition=%s",
                   tostring(job_desc.user_name), tostring(job_desc.alloc_node), cpu_count(job_desc), gpu_count(job_desc),
                   (t == slurm.NO_VAL or t == slurm.INFINITE) and "none" or string.format("%d", t), tostring(job_desc.partition))
  end
  """,
  tests=[({"user_name": "alice", "time_limit": 60}, "OK", None, {"msg": "interactive_request: user=alice host=login01 cpus=1 gpus=0 time=60"}), ({"script": SH}, "OK")])

# ------------------------------------------------------------- special flags
J("block-reboot-flag", "Block --reboot for ordinary users", "special-flags",
  """Reject --reboot from non-administrators. The option reboots every allocated node before the
  job starts, which is slow and wears hardware.""",
  """
  if job_desc.reboot == 1 and uid ~= 0 then
    return reject("--reboot is reserved for administrators.")
  end
  """,
  tests=[({"reboot": 1}, "ERROR"), ({"reboot": 1}, "OK", None, {"uid": 0}), ({}, "OK")])

J("restrict-container-paths", "Allow OCI container bundles only from approved paths", "special-flags",
  """Accept --container only when the bundle path is under an approved directory. Keeps container
  jobs on vetted images stored on a filesystem the compute nodes can read.""",
  """
  local bundle = job_desc.container
  if bundle == nil then return slurm.SUCCESS end
  for _, prefix in ipairs(ALLOWED_PREFIXES) do
    if bundle:sub(1, #prefix) == prefix and not bundle:find("..", 1, true) then return slurm.SUCCESS end
  end
  return reject("Container bundles must be under %s (got %s).", table.concat(ALLOWED_PREFIXES, " or "), bundle)
  """,
  cfg='ALLOWED_PREFIXES = { "/apps/containers/", "/projects/" }',
  tests=[({"container": "/home/alice/bundle"}, "ERROR"), ({"container": "/apps/containers/../../etc"}, "ERROR"),
         ({"container": "/apps/containers/pytorch"}, "OK"), ({}, "OK")])

J("block-burst-buffer-requests", "Restrict burst buffer requests to approved accounts", "special-flags",
  """Reject burst buffer directives from accounts that have not been granted access to the fast
  storage tier.""",
  """
  if job_desc.burst_buffer == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not BB_ACCOUNTS[account] then
    return reject("Account %s does not have burst buffer access. Remove the #BB or #DW lines, or request access.", account)
  end
  """,
  cfg='BB_ACCOUNTS = { physics = true, ["ai-lab"] = true }',
  tests=[({"burst_buffer": "#DW jobdw capacity=100GB"}, "ERROR"), ({"burst_buffer": "#DW jobdw capacity=100GB", "account": "physics"}, "OK"), ({}, "OK")])

J("block-clusters-option", "Block --clusters on single-cluster sites", "special-flags",
  """Reject --clusters (-M). On a site with one cluster it comes from copied scripts and produces a
  confusing error about an unknown cluster name.""",
  """
  if job_desc.clusters ~= nil and job_desc.clusters ~= slurm.CLUSTER_NAME then
    return reject("--clusters=%s is not valid here; this cluster is %s. Remove the option.", job_desc.clusters, slurm.CLUSTER_NAME)
  end
  """,
  tests=[({"clusters": "othersite"}, "ERROR"), ({"clusters": "cluster"}, "OK"), ({}, "OK")],
  caveats=["slurm.CLUSTER_NAME is available in recent Slurm releases only. Replace it with a string constant on older ones."])

J("block-delay-boot", "Block --delay-boot requests", "special-flags",
  """Reject --delay-boot, which controls when nodes may be rebooted to satisfy a feature request,
  on clusters that do not use node feature reboots.""",
  """
  if job_desc.delay_boot ~= slurm.NO_VAL and job_desc.delay_boot ~= 0 then
    return reject("--delay-boot is not supported on this cluster.")
  end
  """,
  tests=[({"delay_boot": 600}, "ERROR"), ({}, "OK")])

J("block-network-option", "Block the --network option", "special-flags",
  """Reject --network, which passes options to the switch plugin. Outside the fabrics that use it,
  it either does nothing or makes the job fail at launch.""",
  """
  if job_desc.network ~= nil then
    return reject("--network is not used on this cluster. Remove it from your submission.")
  end
  """,
  tests=[({"network": "sn_all"}, "ERROR"), ({}, "OK")])

J("restrict-scrontab-jobs", "Keep scrontab jobs small and short", "special-flags",
  """Apply size and time limits to jobs created by scrontab. Recurring jobs are meant for light
  housekeeping, and a large one repeats its cost every time it fires.""",
  """
  if not job_desc.cron_job then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("scrontab jobs are limited to %d CPUs.", MAX_CPUS)
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_MINUTES then
    return reject("scrontab jobs must set a time limit of %d minutes or less (#SCRON -t).", MAX_MINUTES)
  end
  """,
  cfg="""
  MAX_CPUS = 4
  MAX_MINUTES = 60
  """,
  tests=[({"cron_job": True, "num_tasks": 64, "time_limit": 10}, "ERROR"), ({"cron_job": True}, "ERROR"),
         ({"cron_job": True, "time_limit": 30}, "OK"), ({"num_tasks": 64}, "OK")])

J("block-het-jobs", "Block heterogeneous jobs", "special-flags",
  """Reject heterogeneous job submissions on clusters that do not support them operationally, with
  a pointer to the usual alternative.""",
  """
  local offset = job_desc.het_job_offset
  if offset ~= nil and offset ~= slurm.NO_VAL then
    return reject("Heterogeneous jobs are not supported here. Submit the components as separate jobs with --dependency.")
  end
  """,
  tests=[({"het_job_offset": 0}, "ERROR"), ({"het_job_offset": 1}, "ERROR"), ({}, "OK")])

J("default-no-requeue", "Make jobs non-requeueable unless asked", "special-flags",
  """Set --no-requeue on jobs that did not choose, on clusters where JobRequeue=1 is configured for
  the sake of a few workflows. A job that is not restart-safe then fails cleanly after a node crash.""",
  """
  if job_desc.requeue == slurm.NO_VAL16 then job_desc.requeue = 0 end
  """,
  tests=[({}, "OK", {"requeue": 0}), ({"requeue": 1}, "OK", {"requeue": 1})])

J("block-immediate-option", "Block --immediate on batch partitions", "special-flags",
  """Reject --immediate outside the interactive partition. The option cancels the request unless
  nodes are free right now and is often used in polling loops that hammer the controller.""",
  """
  if job_desc.immediate ~= 0 and not in_partition(job_desc, IMMEDIATE_OK_PARTITION) then
    return reject("--immediate is only available in partition %s.", IMMEDIATE_OK_PARTITION)
  end
  """,
  cfg='IMMEDIATE_OK_PARTITION = "debug"',
  tests=[({"immediate": 1}, "ERROR"), ({"immediate": 1, "partition": "debug"}, "OK"), ({}, "OK")])

J("block-acctg-freq", "Block user changes to accounting sample rates", "special-flags",
  """Reject --acctg-freq. Per-job sampling intervals can turn off energy and filesystem profiling,
  or make it so frequent that it perturbs the node.""",
  """
  if job_desc.acctg_freq ~= nil then
    return reject("--acctg-freq is set by the site and cannot be changed per job.")
  end
  """,
  tests=[({"acctg_freq": "task=1"}, "ERROR"), ({}, "OK")])

J("cap-het-job-components", "Limit the number of heterogeneous job components", "special-flags",
  """Allow heterogeneous jobs but cap how many components one may have. Each component is a job
  record of its own, and very wide het jobs are slow to schedule.""",
  """
  local offset = job_desc.het_job_offset
  if offset ~= nil and offset ~= slurm.NO_VAL and offset >= MAX_COMPONENTS then
    return reject("Heterogeneous jobs may have at most %d components.", MAX_COMPONENTS)
  end
  """,
  cfg="MAX_COMPONENTS = 4",
  tests=[({"het_job_offset": 4}, "ERROR"), ({"het_job_offset": 3}, "OK"), ({}, "OK")])

J("block-mcs-label", "Block user-supplied MCS labels", "special-flags",
  """Reject --mcs-label from users on clusters where multi-category security labels are assigned
  by the site, so a job cannot place itself in another group's isolation domain.""",
  """
  if job_desc.mcs_label ~= nil and uid ~= 0 then
    return reject("--mcs-label is assigned by the site and cannot be set by users.")
  end
  """,
  tests=[({"mcs_label": "grp2"}, "ERROR"), ({"mcs_label": "grp2"}, "OK", None, {"uid": 0}), ({}, "OK")])
