D = {"phase": "defaults"}
POST = {"phase": "post", "prefirst": True}

C("cli-default-hint-nomultithread", "Default --hint=nomultithread in the Slurm client", "cli-defaults",
  """Set --hint=nomultithread as the client default so tasks get whole physical cores unless the
  user passes a different --hint. Applied in sbatch, salloc and srun before options are parsed.""",
  defaults="""
  options["hint"] = "nomultithread"
  """,
  tests=[({"type": "sbatch"}, "OK", {"hint": "nomultithread"}, D)],
  caveats=["--hint conflicts with --cpu-bind and --ntasks-per-core; users who pass those see an error until they drop one."])

C("cli-default-time", "Default --time in the Slurm client", "cli-defaults",
  """Give every submission a short default time limit on the client side. Because it is a default,
  any --time on the command line, in the script or in the environment overrides it.""",
  defaults="""
  options["time"] = DEFAULT_TIME
  """,
  cfg='DEFAULT_TIME = "60" -- minutes, or any --time format',
  tests=[({"type": "sbatch"}, "OK", {"time": "60"}, D)])

C("cli-default-mem-per-cpu", "Default --mem-per-cpu in the Slurm client", "cli-defaults",
  """Set a default memory per CPU in sbatch, salloc and srun, visible to the user with -v, instead
  of relying on DefMemPerCPU in slurm.conf.""",
  defaults="""
  options["mem-per-cpu"] = DEFAULT_MEM
  """,
  cfg='DEFAULT_MEM = "2G"',
  tests=[({"type": "salloc"}, "OK", {"mem-per-cpu": "2G"}, D)],
  caveats=["A user who passes --mem gets a conflict with the defaulted --mem-per-cpu on some releases. Test both forms before rollout."])

C("cli-default-partition-from-env", "Take the default partition from an environment variable", "cli-defaults",
  """Use a site environment variable as the default partition, so login nodes or module files can
  steer users to different partitions without editing slurm.conf.""",
  defaults="""
  local wanted = os.getenv(ENV_NAME)
  if wanted ~= nil and wanted ~= "" then options["partition"] = wanted end
  """,
  cfg='ENV_NAME = "HPC_DEFAULT_PARTITION"',
  tests=[({"type": "sbatch"}, "OK", {"partition": "gpu"}, {"phase": "defaults", "env": {"HPC_DEFAULT_PARTITION": "gpu"}}),
         ({"type": "sbatch"}, "OK", {"partition": "@unset"}, D)])

C("cli-default-account-from-file", "Read the default account from a per-user file", "cli-defaults",
  """Set the default account from a one-line file in the user's home directory, letting people
  switch their default project without asking an administrator to change the association.""",
  defaults="""
  local home = os.getenv("HOME")
  if home == nil then return slurm.SUCCESS end
  local fh = io.open(home .. "/" .. FILE_NAME, "r")
  if fh == nil then return slurm.SUCCESS end
  local account = fh:read("*l")
  fh:close()
  if account ~= nil and account:match("^[%w_%-]+$") then options["account"] = account end
  """,
  cfg='FILE_NAME = ".slurm_default_account"',
  tests=[({"type": "sbatch"}, "OK", {"account": "physics"}, {"phase": "defaults", "env": {"HOME": "/home/alice"}, "files": {"/home/alice/.slurm_default_account": "physics\n"}}),
         ({"type": "sbatch"}, "OK", {"account": "@unset"}, {"phase": "defaults", "env": {"HOME": "/home/alice"}}),
         ({"type": "sbatch"}, "OK", {"account": "@unset"}, {"phase": "defaults", "env": {"HOME": "/home/alice"}, "files": {"/home/alice/.slurm_default_account": "bad name; rm\n"}})])

C("cli-default-output-pattern", "Default sbatch output file name pattern", "cli-defaults",
  """Change the default sbatch output name from slurm-%j.out to a pattern that includes the job
  name, so a directory of logs is readable at a glance.""",
  defaults="""
  if options["type"] == "sbatch" then options["output"] = PATTERN end
  """,
  cfg='PATTERN = "%x-%j.out" -- job name, then job id',
  tests=[({"type": "sbatch"}, "OK", {"output": "%x-%j.out"}, D), ({"type": "srun"}, "OK", {"output": "@unset"}, D)])

C("cli-default-gres-flags", "Default --gres-flags=enforce-binding in the client", "cli-defaults",
  """Make enforce-binding the client default so GPU jobs get CPUs on the same socket as their GPUs
  unless the user explicitly asks for disable-binding.""",
  defaults="""
  options["gres-flags"] = "enforce-binding"
  """,
  tests=[({"type": "sbatch"}, "OK", {"gres-flags": "enforce-binding"}, D)])

C("cli-default-cpu-bind", "Default srun CPU binding to cores", "cli-defaults",
  """Set --cpu-bind=cores as the srun default, for clusters whose TaskPluginParam leaves binding
  off and whose users then wonder why MPI ranks wander between cores.""",
  defaults="""
  if options["type"] == "srun" then options["cpu-bind"] = BINDING end
  """,
  cfg='BINDING = "cores"',
  tests=[({"type": "srun"}, "OK", {"cpu-bind": "cores"}, D), ({"type": "sbatch"}, "OK", {"cpu-bind": "@unset"}, D)])

C("cli-default-mpi-type", "Default srun --mpi plugin", "cli-defaults",
  """Set the default --mpi type for srun on the client, for example pmix, so users of several MPI
  stacks do not each need MpiDefault to match their library.""",
  defaults="""
  if options["type"] == "srun" then options["mpi"] = MPI_TYPE end
  """,
  cfg='MPI_TYPE = "pmix"',
  tests=[({"type": "srun"}, "OK", {"mpi": "pmix"}, D), ({"type": "salloc"}, "OK", {"mpi": "@unset"}, D)])

C("cli-default-signal-before-timeout", "Send batch jobs a signal before the time limit", "cli-defaults",
  """Default sbatch to --signal=B:USR1@120 so the batch shell gets SIGUSR1 two minutes before the
  time limit. Scripts that trap it can checkpoint; scripts that do not are unaffected.""",
  defaults="""
  if options["type"] == "sbatch" then options["signal"] = SIGNAL end
  """,
  cfg='SIGNAL = "B:USR1@120" -- signal the batch shell 120 seconds before the limit',
  tests=[({"type": "sbatch"}, "OK", {"signal": "B:USR1@120"}, D), ({"type": "srun"}, "OK", {"signal": "@unset"}, D)],
  caveats=["A bash script without a trap for USR1 is terminated by the signal. Announce the change and give users the trap line."])

C("cli-default-kill-on-bad-exit", "Default srun --kill-on-bad-exit", "cli-defaults",
  """Make srun terminate the whole step as soon as any task exits non-zero. A crashed MPI rank then
  ends the job immediately instead of leaving the rest hanging until the time limit.""",
  defaults="""
  if options["type"] == "srun" then options["kill-on-bad-exit"] = "1" end
  """,
  tests=[({"type": "srun"}, "OK", {"kill-on-bad-exit": "1"}, D), ({"type": "sbatch"}, "OK", {"kill-on-bad-exit": "@unset"}, D)])

C("cli-default-threads-per-core", "Default --threads-per-core=1 in the client", "cli-defaults",
  """Default every request to one thread per core on hyperthreaded clusters. Users who want both
  hardware threads pass --threads-per-core=2.""",
  defaults="""
  options["threads-per-core"] = "1"
  """,
  tests=[({"type": "sbatch"}, "OK", {"threads-per-core": "1"}, D)])

C("cli-default-distribution", "Default task distribution for srun", "cli-defaults",
  """Set a default --distribution for srun so ranks are laid out block-wise across nodes and
  cyclically across sockets, which suits most MPI codes better than the built-in default.""",
  defaults="""
  if options["type"] == "srun" then options["distribution"] = LAYOUT end
  """,
  cfg='LAYOUT = "block:cyclic"',
  tests=[({"type": "srun"}, "OK", {"distribution": "block:cyclic"}, D), ({"type": "sbatch"}, "OK", {"distribution": "@unset"}, D)])

C("cli-default-mem-bind", "Default srun memory binding to local", "cli-defaults",
  """Default --mem-bind=local for srun so each task allocates memory on its own NUMA node, avoiding
  slow remote-node memory access on multi-socket machines.""",
  defaults="""
  if options["type"] == "srun" then options["mem-bind"] = "local" end
  """,
  tests=[({"type": "srun"}, "OK", {"mem-bind": "local"}, D), ({"type": "salloc"}, "OK", {"mem-bind": "@unset"}, D)])

C("cli-default-interactive-time", "Short default time for salloc and srun", "cli-defaults",
  """Give interactive commands a short default time limit while leaving sbatch to the partition
  default. Done on the client, so the limit shows up in the user's own -v output.""",
  defaults="""
  if options["type"] == "salloc" or options["type"] == "srun" then options["time"] = INTERACTIVE_TIME end
  """,
  cfg='INTERACTIVE_TIME = "01:00:00"',
  tests=[({"type": "salloc"}, "OK", {"time": "01:00:00"}, D), ({"type": "sbatch"}, "OK", {"time": "@unset"}, D)])

C("cli-default-qos-by-login-host", "Default QOS from the login host name", "cli-defaults",
  """Pick the default QOS from the host the command runs on, for sites where teaching and research
  users log in to different nodes.""",
  defaults="""
  local host = os.getenv("HOSTNAME") or ""
  for prefix, qos in pairs(BY_HOST_PREFIX) do
    if host:sub(1, #prefix) == prefix then options["qos"] = qos end
  end
  """,
  cfg='BY_HOST_PREFIX = { ["teach-login"] = "teaching" }',
  tests=[({"type": "sbatch"}, "OK", {"qos": "teaching"}, {"phase": "defaults", "env": {"HOSTNAME": "teach-login1"}}),
         ({"type": "sbatch"}, "OK", {"qos": "@unset"}, {"phase": "defaults", "env": {"HOSTNAME": "login1"}})],
  caveats=["HOSTNAME is a shell variable and is not always exported. Export it in the site profile or this does nothing."])

# ------------------------------------------------------------- validation
C("cli-require-time", "Require --time in the Slurm client", "cli-validation",
  """Stop sbatch, salloc and srun in the user's terminal when no time limit was given, before the
  request reaches the controller.""",
  pre_submit="""
  if options["time"] == nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("No time limit given. Add --time=HH:MM:SS.")
  end
  """,
  tests=[({"type": "sbatch"}, "ERROR"), ({"type": "sbatch", "time": "30"}, "OK"), ({"type": "srun"}, "OK", None, {"env": {"SLURM_JOB_ID": "5"}})],
  caveats=["cli_filter can be bypassed by a user with their own Slurm build. Enforce the same rule in job_submit if it matters."])

C("cli-require-account", "Require --account in the Slurm client", "cli-validation",
  """Refuse to submit without -A, with the error printed by the client. Steps launched inside an
  existing allocation are exempt because they inherit the job's account.""",
  pre_submit="""
  if options["account"] == nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("Specify the account to charge: -A <account>. List yours with: %s", LIST_COMMAND)
  end
  """,
  cfg='LIST_COMMAND = "sacctmgr -nP show assoc user=$USER format=account"',
  tests=[({"type": "sbatch"}, "ERROR"), ({"type": "sbatch", "account": "p1"}, "OK"), ({"type": "srun"}, "OK", None, {"env": {"SLURM_JOB_ID": "5"}})])

C("cli-block-wrap", "Block sbatch --wrap in the client", "cli-validation",
  """Reject sbatch --wrap at the command line, so one-liner jobs that leave no script behind never
  get submitted.""",
  pre_submit="""
  if options["type"] == "sbatch" and options["wrap"] ~= nil then
    return client_reject("--wrap is not accepted here. Put the command in a script file.")
  end
  """,
  tests=[({"type": "sbatch", "wrap": "hostname"}, "ERROR"), ({"type": "sbatch"}, "OK")])

C("cli-require-partition-for-gpus", "Require a partition when requesting GPUs", "cli-validation",
  """Catch GPU requests that name no partition, in the client, and tell the user which partition
  has GPUs.""",
  pre_submit="""
  local wants_gpu = options["gpus"] or options["gpus-per-node"] or options["gpus-per-task"] or
                    (options["gres"] and options["gres"]:find("gpu", 1, true))
  if wants_gpu and options["partition"] == nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("GPU jobs must name a GPU partition, for example -p %s.", GPU_PARTITION)
  end
  """,
  cfg='GPU_PARTITION = "gpu"',
  tests=[({"type": "sbatch", "gpus": "2"}, "ERROR"), ({"type": "sbatch", "gres": "gpu:a100:1"}, "ERROR"),
         ({"type": "sbatch", "gpus": "2", "partition": "gpu"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-block-srun-outside-allocation", "Block bare srun on login nodes", "cli-validation",
  """Reject srun when it is run outside an allocation, pointing the user to salloc or sbatch. Stops
  srun being used as a way to start work straight from the login node.""",
  pre_submit="""
  if options["type"] == "srun" and os.getenv("SLURM_JOB_ID") == nil and options["pty"] == nil then
    return client_reject("Run srun inside a job. Use sbatch for batch work or salloc for an interactive allocation.")
  end
  """,
  tests=[({"type": "srun"}, "ERROR"), ({"type": "srun"}, "OK", None, {"env": {"SLURM_JOB_ID": "77"}}),
         ({"type": "srun", "pty": "set"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-block-sbatch-inside-job", "Block sbatch from inside a running job", "cli-validation",
  """Refuse sbatch when it is invoked from within a job, unless the user sets an override variable.
  A client-side guard against accidental recursive submission.""",
  pre_submit="""
  if options["type"] == "sbatch" and os.getenv("SLURM_JOB_ID") ~= nil and os.getenv(OVERRIDE) ~= "1" then
    return client_reject("sbatch was called from inside job %s. If that is intended, set %s=1.", os.getenv("SLURM_JOB_ID"), OVERRIDE)
  end
  """,
  cfg='OVERRIDE = "ALLOW_NESTED_SBATCH"',
  tests=[({"type": "sbatch"}, "ERROR", None, {"env": {"SLURM_JOB_ID": "5"}}), ({"type": "sbatch"}, "OK", None, {"env": {"SLURM_JOB_ID": "5", "ALLOW_NESTED_SBATCH": "1"}}),
         ({"type": "sbatch"}, "OK")])

C("cli-block-scripts-from-tmp", "Refuse batch scripts stored in /tmp", "cli-validation",
  """Reject sbatch when the script path is under /tmp or another node-local directory. The script
  is copied at submit time, but everything it refers to next to itself will be missing on the node.""",
  pre_submit="""
  if options["type"] ~= "sbatch" or options.argv == nil then return slurm.SUCCESS end
  local script = options.argv[1] or ""
  for _, prefix in ipairs(LOCAL_PREFIXES) do
    if script:sub(1, #prefix) == prefix then
      return client_reject("%s is on this login node's local disk. Keep job scripts on a shared filesystem.", script)
    end
  end
  """,
  cfg='LOCAL_PREFIXES = { "/tmp/", "/var/tmp/", "/dev/shm/" }',
  tests=[({"type": "sbatch", "argv": ["/tmp/run.sh"]}, "ERROR"), ({"type": "sbatch", "argv": ["/home/a/run.sh"]}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-block-ld-preload", "Refuse to submit with LD_PRELOAD set", "cli-validation",
  """Stop submission in the client when LD_PRELOAD is set in the calling shell. Works for salloc
  and srun too, which a job_submit check on the batch environment cannot see.""",
  pre_submit="""
  local preload = os.getenv("LD_PRELOAD")
  if preload ~= nil and preload ~= "" then
    return client_reject("LD_PRELOAD is set (%s) and would follow the job to the compute nodes. Unset it first.", preload)
  end
  """,
  tests=[({"type": "salloc"}, "ERROR", None, {"env": {"LD_PRELOAD": "/x.so"}}), ({"type": "salloc"}, "OK")])

C("cli-limit-array-size", "Limit job array size in the client", "cli-validation",
  """Check --array in sbatch against a maximum range and fail fast with a clear message, without a
  round trip to the controller.""",
  pre_submit="""
  local spec = options["array"]
  if spec == nil then return slurm.SUCCESS end
  local lo, hi = spec:match("^(%d+)%-(%d+)")
  if lo and tonumber(hi) - tonumber(lo) + 1 > MAX_TASKS then
    return client_reject("--array=%s has more than %d tasks.", spec, MAX_TASKS)
  end
  """,
  cfg="MAX_TASKS = 10000",
  tests=[({"type": "sbatch", "array": "1-50000"}, "ERROR"), ({"type": "sbatch", "array": "1-100%5"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-block-nodelist", "Block --nodelist in the client", "cli-validation",
  """Reject -w/--nodelist in sbatch and salloc at the command line. srun inside an allocation may
  still use it to place a step on one of the job's own nodes.""",
  pre_submit="""
  if options["nodelist"] ~= nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("--nodelist is not available. Use --constraint to choose a node type.")
  end
  """,
  tests=[({"type": "sbatch", "nodelist": "node01"}, "ERROR"), ({"type": "srun", "nodelist": "node01"}, "OK", None, {"env": {"SLURM_JOB_ID": "5"}}), ({"type": "sbatch"}, "OK")])

C("cli-require-job-name", "Require --job-name for sbatch", "cli-validation",
  """Make sbatch fail when no job name is given on the command line or in the script, so jobs are
  not all named after a generic run.sh.""",
  pre_submit="""
  if options["type"] == "sbatch" and options["job-name"] == nil then
    return client_reject("Name your job with -J <name>.")
  end
  """,
  tests=[({"type": "sbatch"}, "ERROR"), ({"type": "sbatch", "job-name": "relax"}, "OK"), ({"type": "srun"}, "OK")])

C("cli-cap-interactive-gpus", "Cap GPUs for salloc and srun in the client", "cli-validation",
  """Limit interactive GPU requests in the client, with the message shown right at the prompt where
  the user typed the command.""",
  pre_submit="""
  if options["type"] == "sbatch" or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local wanted = tonumber((options["gpus"] or ""):match("(%d+)$")) or tonumber((options["gres"] or ""):match("gpu[:%w_]-:?(%d+)$")) or 0
  if wanted > MAX_GPUS then
    return client_reject("Interactive sessions may use at most %d GPU(s); use sbatch for %d.", MAX_GPUS, wanted)
  end
  """,
  cfg="MAX_GPUS = 1",
  tests=[({"type": "salloc", "gpus": "4"}, "ERROR"), ({"type": "salloc", "gres": "gpu:a100:2"}, "ERROR"), ({"type": "salloc", "gpus": "a100:1"}, "OK"),
         ({"type": "sbatch", "gpus": "8"}, "OK")])

C("cli-validate-partition-names", "Check partition names in the client", "cli-validation",
  """Compare -p against the list of partitions and suggest the closest match for a near miss, so a
  typo is corrected at the prompt.""",
  pre_submit="""
  local wanted = options["partition"]
  if wanted == nil then return slurm.SUCCESS end
  for name in wanted:gmatch("[^,]+") do
    if not PARTITIONS[name] then
      local hint = ""
      for known in pairs(PARTITIONS) do
        if known:lower() == name:lower() or known:sub(1, 3) == name:sub(1, 3) then hint = " Did you mean '" .. known .. "'?" end
      end
      return client_reject("Unknown partition '%s'.%s", name, hint)
    end
  end
  """,
  cfg="PARTITIONS = { batch = true, debug = true, gpu = true, long = true, bigmem = true }",
  tests=[({"type": "sbatch", "partition": "GPU"}, "ERROR", None, {"msg": "Did you mean 'gpu'?"}), ({"type": "sbatch", "partition": "batch,gpu"}, "OK"), ({"type": "sbatch"}, "OK")],
  caveats=["The partition list is a copy in the script and must be updated with slurm.conf."])

C("cli-block-x11-for-batch", "Reject --x11 on sbatch", "cli-validation",
  """Reject X11 forwarding on batch jobs, where there is no display to forward to and the job
  fails at start with a cryptic message.""",
  pre_submit="""
  if options["type"] == "sbatch" and options["x11"] ~= nil then
    return client_reject("--x11 only works with salloc or srun, not sbatch.")
  end
  """,
  tests=[({"type": "sbatch", "x11": "all"}, "ERROR"), ({"type": "srun", "x11": "all"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-block-root", "Refuse to submit jobs as root", "cli-validation",
  """Stop sbatch, salloc and srun when the calling user is root, unless an override variable is
  set. Saves administrators from launching test jobs with full privileges by habit.""",
  pre_submit="""
  if os.getenv("USER") == "root" and os.getenv(OVERRIDE) ~= "1" then
    return client_reject("You are root. Submit as yourself, or set %s=1 if you mean it.", OVERRIDE)
  end
  """,
  cfg='OVERRIDE = "SLURM_ALLOW_ROOT"',
  tests=[({"type": "sbatch"}, "ERROR", None, {"env": {"USER": "root"}}), ({"type": "sbatch"}, "OK", None, {"env": {"USER": "root", "SLURM_ALLOW_ROOT": "1"}}),
         ({"type": "sbatch"}, "OK", None, {"env": {"USER": "alice"}})])

C("cli-block-submit-from-home", "Refuse sbatch from the top of the home directory", "cli-validation",
  """Reject sbatch when the current directory is the user's home directory itself, which fills with
  hundreds of slurm-*.out files. Subdirectories of home are fine.""",
  pre_submit="""
  local pwd, home = os.getenv("PWD"), os.getenv("HOME")
  if options["type"] == "sbatch" and options["chdir"] == nil and options["output"] == nil and pwd ~= nil and pwd == home then
    return client_reject("Submit from a project or run directory, not from the top of your home directory.")
  end
  """,
  tests=[({"type": "sbatch"}, "ERROR", None, {"env": {"PWD": "/home/alice", "HOME": "/home/alice"}}),
         ({"type": "sbatch"}, "OK", None, {"env": {"PWD": "/home/alice/run1", "HOME": "/home/alice"}}),
         ({"type": "sbatch", "output": "logs/%j.out"}, "OK", None, {"env": {"PWD": "/home/alice", "HOME": "/home/alice"}})])

C("cli-cap-interactive-tasks", "Cap task count for interactive commands", "cli-validation",
  """Reject large --ntasks values on salloc and on srun outside an allocation, directing the user
  to sbatch for work of that size.""",
  pre_submit="""
  if options["type"] == "sbatch" or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local tasks = tonumber(options["ntasks"] or "1") or 1
  if tasks > MAX_TASKS then
    return client_reject("Interactive sessions are limited to %d tasks. Submit larger runs with sbatch.", MAX_TASKS)
  end
  """,
  cfg="MAX_TASKS = 16",
  tests=[({"type": "salloc", "ntasks": "128"}, "ERROR"), ({"type": "salloc", "ntasks": "8"}, "OK"), ({"type": "sbatch", "ntasks": "128"}, "OK")])

C("cli-block-oversubscribe", "Reject --oversubscribe in the client", "cli-validation",
  """Refuse -s/--oversubscribe at the command line, with an explanation, on clusters that do not
  allow jobs to share allocated cores.""",
  pre_submit="""
  if options["oversubscribe"] ~= nil then
    return client_reject("--oversubscribe is not available on this cluster.")
  end
  """,
  tests=[({"type": "sbatch", "oversubscribe": "set"}, "ERROR"), ({"type": "sbatch"}, "OK")])

C("cli-validate-constraint-names", "Check --constraint feature names in the client", "cli-validation",
  """Validate feature names in --constraint against the site's list while the user is still at the
  prompt, listing the valid names on a typo.""",
  pre_submit="""
  local wanted = options["constraint"]
  if wanted == nil then return slurm.SUCCESS end
  for name in wanted:gmatch("[%a_][%w_%-%.]*") do
    if not FEATURES[name] then
      return client_reject("Unknown feature '%s' in --constraint. Valid: %s.", name, FEATURE_NAMES)
    end
  end
  """,
  cfg="""
  FEATURES = { icelake = true, skylake = true, a100 = true, ib = true }
  FEATURE_NAMES = "a100, ib, icelake, skylake"
  """,
  tests=[({"type": "sbatch", "constraint": "icelake&ib"}, "OK"), ({"type": "sbatch", "constraint": "icelak"}, "ERROR"), ({"type": "sbatch"}, "OK")])

C("cli-block-exclusive-interactive", "Reject --exclusive on interactive commands", "cli-validation",
  """Refuse --exclusive for salloc and for srun outside a job, so interactive shells cannot hold
  whole nodes.""",
  pre_submit="""
  if options["type"] ~= "sbatch" and options["exclusive"] ~= nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("--exclusive is not available for interactive sessions.")
  end
  """,
  tests=[({"type": "salloc", "exclusive": "exclusive"}, "ERROR"), ({"type": "sbatch", "exclusive": "exclusive"}, "OK"),
         ({"type": "srun", "exclusive": "exclusive"}, "OK", None, {"env": {"SLURM_JOB_ID": "5"}})])

C("cli-require-mem", "Require a memory option in the client", "cli-validation",
  """Fail sbatch and salloc at the prompt when none of --mem, --mem-per-cpu or --mem-per-gpu is
  given.""",
  pre_submit="""
  if os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  if options["mem"] == nil and options["mem-per-cpu"] == nil and options["mem-per-gpu"] == nil then
    return client_reject("No memory request. Add --mem=<size> or --mem-per-cpu=<size>.")
  end
  """,
  tests=[({"type": "sbatch"}, "ERROR"), ({"type": "sbatch", "mem": "4G"}, "OK"), ({"type": "sbatch", "mem-per-gpu": "32G"}, "OK")])

C("cli-reject-mem-without-unit", "Catch tiny --mem values missing a unit", "cli-validation",
  """Reject --mem and --mem-per-cpu values that are small bare numbers, such as --mem=16. Slurm
  reads them as megabytes; the user nearly always meant gigabytes.""",
  pre_submit="""
  for _, key in ipairs({ "mem", "mem-per-cpu", "mem-per-gpu" }) do
    local value = options[key]
    if value ~= nil and value:match("^%d+$") and tonumber(value) > 0 and tonumber(value) < SMALLEST_MB then
      return client_reject("--%s=%s means %s MB. If you meant gigabytes, write --%s=%sG.", key, value, value, key, value)
    end
  end
  """,
  cfg="SMALLEST_MB = 256 -- bare numbers below this are treated as a missing unit",
  tests=[({"type": "sbatch", "mem": "16"}, "ERROR", None, {"msg": "--mem=16G"}), ({"type": "sbatch", "mem": "16G"}, "OK"),
         ({"type": "sbatch", "mem": "4000"}, "OK"), ({"type": "sbatch", "mem": "0"}, "OK")])

# --------------------------------------------------------------- guidance
C("cli-log-submission", "Print the job id and a status command after submit", "cli-guidance",
  """After a successful submission, print the job id with the exact squeue and scancel commands for
  it. Small, but it answers the first question every new user asks.""",
  pre_submit="""
  slurm.cli_store(0, options["type"])
  """,
  post="""
  local kind = slurm.cli_retrieve(0)
  if kind == "sbatch" then
    client_note("Job %d submitted. Status: squeue -j %d   Cancel: scancel %d", job_id, job_id, job_id)
  end
  """,
  tests=[({"type": "sbatch"}, "OK", None, {"phase": "post", "prefirst": True, "job_id": 4242, "msg": "squeue -j 4242"}), ({"type": "srun"}, "OK", None, POST)])

C("cli-warn-pty-long-time", "Warn about long interactive pty sessions", "cli-guidance",
  """Print advice when srun --pty is combined with a time limit over an hour. Long terminal
  sessions are fragile; a dropped connection kills the work.""",
  pre_submit="""
  if options["type"] == "srun" and options["pty"] ~= nil and options["time"] ~= nil then
    local minutes = slurm.time_str2mins(options["time"])
    if minutes ~= slurm.NO_VAL and minutes > MAX_MINUTES then
      client_note("Interactive shells longer than %d minutes are fragile. Use sbatch, or run inside tmux on the login node.", MAX_MINUTES)
    end
  end
  """,
  cfg="MAX_MINUTES = 60",
  tests=[({"type": "srun", "pty": "set", "time": "8:00:00"}, "OK", None, {"msg": "fragile"}), ({"type": "srun", "pty": "set", "time": "30"}, "OK")])

C("cli-warn-time-as-minutes", "Explain bare-number --time values", "cli-guidance",
  """When --time is a bare number, tell the user it was read as minutes and show the equivalent in
  days and hours. --time=24 meaning 24 minutes is a classic surprise.""",
  pre_submit="""
  local value = options["time"]
  if value ~= nil and value:match("^%d+$") and tonumber(value) > 0 then
    local minutes = tonumber(value)
    client_note("--time=%s is read as %d minutes (%d h %02d min). Use HH:MM:SS or D-HH:MM for other units.",
                value, minutes, math.floor(minutes / 60), minutes % 60)
  end
  """,
  tests=[({"type": "sbatch", "time": "24"}, "OK", None, {"msg": "24 minutes (0 h 24 min)"}), ({"type": "sbatch", "time": "24:00:00"}, "OK")])

C("cli-record-submission-history", "Keep a per-user history of submissions", "cli-guidance",
  """Append each submission to a history file in the user's home directory: time, job id, command
  type, directory and script. Answers the question of where a job was submitted from.""",
  pre_submit="""
  local script = options.argv and options.argv[1] or ""
  slurm.cli_store(0, string.format("%s\\t%s\\t%s", options["type"], os.getenv("PWD") or "?", script))
  """,
  post="""
  local home, saved = os.getenv("HOME"), slurm.cli_retrieve(0)
  if home == nil or saved == nil then return slurm.SUCCESS end
  local fh = io.open(home .. "/" .. HISTORY_FILE, "a")
  if fh ~= nil then
    fh:write(string.format("%s\\t%d\\t%s\\n", os.date("%Y-%m-%dT%H:%M:%S"), job_id, saved))
    fh:close()
  end
  """,
  cfg='HISTORY_FILE = ".slurm_history"',
  tests=[({"type": "sbatch", "argv": ["run.sh"]}, "OK", None, {"phase": "post", "prefirst": True, "job_id": 99, "env": {"HOME": "/home/alice", "PWD": "/scratch/alice/r1"},
          "wrote": {"/home/alice/.slurm_history": "\t99\tsbatch\t/scratch/alice/r1\trun.sh"}})])

C("cli-show-core-hours", "Show the core-hours a job could consume", "cli-guidance",
  """Before submitting, print the maximum core-hours the request could use, from tasks, CPUs per
  task and time limit. Makes the cost of a request visible while it can still be changed.""",
  pre_submit="""
  if options["time"] == nil or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local minutes = slurm.time_str2mins(options["time"])
  if minutes == slurm.NO_VAL or minutes == slurm.INFINITE then return slurm.SUCCESS end
  local cpus = (tonumber(options["ntasks"] or "1") or 1) * (tonumber(options["cpus-per-task"] or "1") or 1)
  client_note("This request can use up to %.0f core-hours (%d CPUs x %s).", cpus * minutes / 60, cpus, options["time"])
  """,
  tests=[({"type": "sbatch", "time": "2:00:00", "ntasks": "64", "cpus-per-task": "2"}, "OK", None, {"msg": "256 core-hours (128 CPUs"}), ({"type": "sbatch"}, "OK")])

C("cli-show-notice", "Show a site notice in the client before submit", "cli-guidance",
  """Print the first lines of a notice file each time a user runs sbatch or salloc. Client-side, so
  it adds no work to the controller.""",
  pre_submit="""
  if options["type"] == "srun" then return slurm.SUCCESS end
  local fh = io.open(NOTICE_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local shown = 0
  for line in fh:lines() do
    if shown < MAX_LINES and line:match("%S") then client_note("%s", line); shown = shown + 1 end
  end
  fh:close()
  """,
  cfg="""
  NOTICE_FILE = "/etc/slurm/client_notice"
  MAX_LINES = 2
  """,
  tests=[({"type": "sbatch"}, "OK", None, {"msg": "Maintenance 12 Jan", "files": {"/etc/slurm/client_notice": "Maintenance 12 Jan 08:00-17:00\n"}}), ({"type": "sbatch"}, "OK")])

C("cli-debug-dump-options", "Dump client options as JSON on demand", "cli-guidance",
  """When a debug environment variable is set, print every option the client is about to send, as
  JSON. Lets support staff see the fully merged result of defaults, script and command line.""",
  pre_submit="""
  if os.getenv(DEBUG_VAR) == "1" then
    slurm.log_info("%s options: %s", options["type"], slurm.json_cli_options(options))
    slurm.log_info("environment: %s", slurm.json_env())
  end
  """,
  cfg='DEBUG_VAR = "SLURM_CLI_DEBUG"',
  tests=[({"type": "sbatch"}, "OK", None, {"env": {"SLURM_CLI_DEBUG": "1"}, "msg": "sbatch options:"}), ({"type": "sbatch"}, "OK")])

C("cli-warn-gpu-without-cpus", "Warn about GPU jobs with a single CPU", "cli-guidance",
  """Point out GPU requests that leave the CPU count at one. Data loading then starves the GPU, and
  the user sees low utilization without knowing why.""",
  pre_submit="""
  local wants_gpu = options["gpus"] or options["gpus-per-node"] or (options["gres"] and options["gres"]:find("gpu", 1, true))
  if wants_gpu and options["cpus-per-task"] == nil and options["cpus-per-gpu"] == nil and options["ntasks"] == nil then
    client_note("You asked for GPUs but only one CPU. Most training jobs need several; try --cpus-per-gpu=%d.", SUGGESTED)
  end
  """,
  cfg="SUGGESTED = 8",
  tests=[({"type": "sbatch", "gpus": "1"}, "OK", None, {"msg": "--cpus-per-gpu=8"}), ({"type": "sbatch", "gpus": "1", "cpus-per-task": "8"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-write-job-id-file", "Write the new job id to a file", "cli-guidance",
  """After submission, write the job id to the file named in an environment variable. Makes it easy
  for wrapper scripts and CI pipelines to pick up the id without parsing sbatch output.""",
  post="""
  local path = os.getenv(ENV_NAME)
  if path == nil or path == "" then return slurm.SUCCESS end
  local fh = io.open(path, "w")
  if fh ~= nil then
    fh:write(string.format("%d\\n", job_id))
    fh:close()
  end
  """,
  cfg='ENV_NAME = "SLURM_JOBID_FILE"',
  tests=[({"type": "sbatch"}, "OK", None, {"phase": "post", "job_id": 321, "env": {"SLURM_JOBID_FILE": "/scratch/a/last_job"}, "wrote": {"/scratch/a/last_job": "321"}}),
         ({"type": "sbatch"}, "OK", None, {"phase": "post"})])

C("cli-suggest-gpus-option", "Suggest --gpus instead of --gres=gpu", "cli-guidance",
  """Tell users who write --gres=gpu:N about the newer --gpus family of options, which also enable
  --cpus-per-gpu and --mem-per-gpu.""",
  pre_submit="""
  local gres = options["gres"]
  if gres ~= nil and gres:match("^gpu") and options["gpus"] == nil then
    client_note("Tip: --gpus-per-node=%s does the same as --gres=%s and works with --cpus-per-gpu and --mem-per-gpu.",
                gres:gsub("^gpu:?", ""), gres)
  end
  """,
  tests=[({"type": "sbatch", "gres": "gpu:a100:2"}, "OK", None, {"msg": "--gpus-per-node=a100:2"}), ({"type": "sbatch", "gres": "tmp:10"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-warn-large-request", "Ask users to double-check very large requests", "cli-guidance",
  """Print a prominent note when the node or task count is far above typical, so a stray zero is
  noticed before the job sits at the top of the queue.""",
  pre_submit="""
  local nodes = tonumber((options["nodes"] or ""):match("^(%d+)")) or 0
  local tasks = tonumber(options["ntasks"] or "0") or 0
  if nodes >= BIG_NODES or tasks >= BIG_TASKS then
    client_note("Large request: %d nodes, %d tasks. If that was a typo, cancel with scancel and resubmit.", nodes, tasks)
  end
  """,
  cfg="""
  BIG_NODES = 64
  BIG_TASKS = 4096
  """,
  tests=[({"type": "sbatch", "nodes": "200"}, "OK", None, {"msg": "Large request: 200 nodes"}), ({"type": "sbatch", "nodes": "2-4"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-warn-no-output-dir", "Remind users that output directories are not created", "cli-guidance",
  """When --output names a subdirectory, remind the user that Slurm does not create it. A missing
  logs/ directory makes the job fail immediately with no log to explain why.""",
  pre_submit="""
  local out = options["output"]
  if options["type"] == "sbatch" and out ~= nil then
    local dir = out:match("^(.*)/[^/]*$")
    if dir ~= nil and dir ~= "" and not dir:find("%", 1, true) then
      client_note("Slurm does not create '%s'. Make sure it exists (mkdir -p %s) or the job will fail at start.", dir, dir)
    end
  end
  """,
  tests=[({"type": "sbatch", "output": "logs/run-%j.out"}, "OK", None, {"msg": "mkdir -p logs"}), ({"type": "sbatch", "output": "run-%j.out"}, "OK"), ({"type": "sbatch"}, "OK")])

C("cli-syslog-submissions", "Send a syslog line for every client submission", "cli-guidance",
  """Log each successful submission to the login node's syslog with user, job id and command type.
  Gives security teams a record on the login node that users cannot edit.""",
  pre_submit="""
  slurm.cli_store(0, options["type"])
  """,
  post="""
  local kind = slurm.cli_retrieve(0) or "?"
  os.execute(string.format("logger -t slurm-cli -p user.info 'user=%s type=%s job=%d'",
                           (os.getenv("USER") or "?"):gsub("[^%w_%.%-]", ""), kind, job_id))
  """,
  tests=[({"type": "sbatch"}, "OK", None, {"phase": "post", "prefirst": True, "job_id": 77, "env": {"USER": "alice"}, "ran": ["logger -t slurm-cli -p user.info 'user=alice type=sbatch job=77'"]})],
  caveats=["Spawns logger once per submission from the user's process. Harmless on login nodes, noticeable in tight submit loops."])
