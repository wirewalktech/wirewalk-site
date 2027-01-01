NV = "@slurm.NO_VAL"
INF = "@slurm.INFINITE"
NICE0 = 2147483648

J("route-by-time-limit", "Route jobs to a partition by time limit", "partitions",
  """Choose a partition from the time limit when the user named none: short jobs to the debug
  partition, long ones to the long partition, the rest to the default.""",
  """
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, rule in ipairs(RULES) do
    if t ~= slurm.INFINITE and t <= rule.upto then
      job_desc.partition = rule.partition
      return slurm.SUCCESS
    end
  end
  job_desc.partition = LONGEST
  """,
  cfg="""
  RULES = {                               -- first match wins; upto is in minutes
    { upto = 30,   partition = "debug" },
    { upto = 2880, partition = "batch" },
  }
  LONGEST = "long" -- anything longer, including UNLIMITED
  """,
  tests=[({"time_limit": 20}, "OK", {"partition": "debug"}), ({"time_limit": 600}, "OK", {"partition": "batch"}),
         ({"time_limit": 9000}, "OK", {"partition": "long"}), ({"time_limit": INF}, "OK", {"partition": "long"}),
         ({}, "OK", {"partition": "@unset"}), ({"time_limit": 20, "partition": "gpu"}, "OK", {"partition": "gpu"})])

J("route-bigmem-by-memory", "Route large-memory jobs to the bigmem partition", "partitions",
  """Move a job to the large-memory partition when its per-node memory request is more than a
  standard node has and the user named no partition.""",
  """
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local mem, per_cpu = mem_mb(job_desc)
  if not mem then return slurm.SUCCESS end
  if per_cpu then mem = mem * cpu_count(job_desc) / node_count(job_desc) end
  if mem > STANDARD_NODE_MB then
    job_desc.partition = BIGMEM_PARTITION
    note("Memory request needs a large-memory node; job sent to partition %s.", BIGMEM_PARTITION)
  end
  """,
  cfg="""
  STANDARD_NODE_MB = 256000 -- usable memory of a standard node, in MB
  BIGMEM_PARTITION = "bigmem"
  """,
  tests=[({"min_mem_per_node": 500000}, "OK", {"partition": "bigmem"}), ({"min_mem_per_node": 100000}, "OK", {"partition": "@unset"}),
         ({"min_mem_per_cpu": 8000, "num_tasks": 64}, "OK", {"partition": "bigmem"}),
         ({"min_mem_per_node": 500000, "partition": "batch"}, "OK", {"partition": "batch"})])

J("route-by-node-count", "Route jobs to a partition by node count", "partitions",
  """Send wide jobs to the partition built for them and everything else to the general partition,
  when the submission names no partition.""",
  """
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  if node_count(job_desc) >= WIDE_NODES then
    job_desc.partition = WIDE_PARTITION
  end
  """,
  cfg="""
  WIDE_NODES = 16 -- jobs this wide or wider
  WIDE_PARTITION = "long" -- go here
  """,
  tests=[({"min_nodes": 32}, "OK", {"partition": "long"}), ({"min_nodes": 4}, "OK", {"partition": "@unset"}),
         ({"min_nodes": 32, "partition": "batch"}, "OK", {"partition": "batch"})])

J("reject-unknown-partition", "Reject unknown or inaccessible partition names", "partitions",
  """Reject a partition name the user cannot use and list the ones they can. part_list only holds
  partitions the submitting user may access, so the list in the message is specific to them.""",
  """
  for _, name in ipairs(partitions_of(job_desc)) do
    if part_list[name] == nil then
      local names = {}
      for n in pairs(part_list) do names[#names + 1] = n end
      table.sort(names)
      return reject_with(slurm.ESLURM_INVALID_PARTITION_NAME,
                         "Partition '%s' does not exist or is not open to you. You can use: %s.",
                         name, table.concat(names, ", "))
    end
  end
  """,
  tests=[({"partition": "gpuu"}, "ESLURM_INVALID_PARTITION_NAME", None, {"msg": "batch, bigmem, debug, gpu, long"}),
         ({"partition": "gpu"}, "OK"), ({"partition": "batch,nope"}, "ESLURM_INVALID_PARTITION_NAME"), ({}, "OK")])

J("add-overflow-partition", "Add an overflow partition to every request", "partitions",
  """Append a second partition to single-partition requests so the job starts in whichever has room
  first. A common way to let jobs spill onto idle condo or preemptible nodes.""",
  """
  local names = partitions_of(job_desc)
  if #names == 1 and OVERFLOW[names[1]] then
    job_desc.partition = names[1] .. "," .. OVERFLOW[names[1]]
  end
  """,
  cfg='OVERFLOW = { batch = "long" } -- primary partition -> overflow partition',
  tests=[({"partition": "batch"}, "OK", {"partition": "batch,long"}), ({"partition": "gpu"}, "OK", {"partition": "gpu"}),
         ({"partition": "batch,debug"}, "OK", {"partition": "batch,debug"}), ({}, "OK", {"partition": "@unset"})],
  caveats=["The job must be valid in both partitions (time limit, node count, account access) or it is rejected."])

J("reject-multi-partition", "Reject jobs that list several partitions", "partitions",
  """Refuse -p with a comma-separated list. Sites that charge differently per partition, or that
  route jobs themselves, need each job tied to exactly one.""",
  """
  if job_desc.partition ~= nil and job_desc.partition:find(",", 1, true) then
    return reject("Submit to one partition at a time; '%s' lists several.", job_desc.partition)
  end
  """,
  mod="same",
  tests=[({"partition": "batch,gpu"}, "ERROR"), ({"partition": "batch"}, "OK"), ({}, "OK")])

J("cap-partition-list-length", "Limit how many partitions a job may list", "partitions",
  """Allow multi-partition submissions but cap the number of partitions. Each extra partition
  multiplies the scheduler's work for that job on every pass.""",
  """
  local names = partitions_of(job_desc)
  if #names > MAX_PARTITIONS then
    return reject("%d partitions listed; at most %d are allowed.", #names, MAX_PARTITIONS)
  end
  """,
  cfg="MAX_PARTITIONS = 3 -- per job",
  tests=[({"partition": "a,b,c,d"}, "ERROR"), ({"partition": "a,b,c"}, "OK"), ({}, "OK")])

J("alias-retired-partitions", "Rewrite retired partition names to new ones", "partitions",
  """Map old partition names onto their replacements at submit time, with a notice. Lets you rename
  or merge partitions without breaking every user script on the same day.""",
  """
  local names, changed = partitions_of(job_desc), false
  for i, name in ipairs(names) do
    if ALIASES[name] then
      note("Partition '%s' was renamed to '%s'. Please update your script.", name, ALIASES[name])
      names[i] = ALIASES[name]
      changed = true
    end
  end
  if changed then job_desc.partition = table.concat(names, ",") end
  """,
  cfg='ALIASES = { normal = "batch", k80 = "gpu" } -- old name -> new name',
  tests=[({"partition": "normal"}, "OK", {"partition": "batch"}), ({"partition": "k80,debug"}, "OK", {"partition": "gpu,debug"}),
         ({"partition": "batch"}, "OK", {"partition": "batch"}), ({}, "OK")])

J("default-partition-by-account", "Choose the default partition from the account", "partitions",
  """When no partition is named, pick one from the charge account. Useful where each department owns
  a partition and users should land on their own hardware by default.""",
  """
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account
  local target = account and BY_ACCOUNT[account]
  if target then job_desc.partition = target end
  """,
  cfg='BY_ACCOUNT = { ["ai-lab"] = "gpu", genomics = "bigmem" } -- account -> partition',
  tests=[({"account": "ai-lab"}, "OK", {"partition": "gpu"}), ({"account": "genomics"}, "OK", {"partition": "bigmem"}),
         ({}, "OK", {"partition": "@unset"}), ({"account": "ai-lab", "partition": "debug"}, "OK", {"partition": "debug"})])

J("default-partition-by-submit-host", "Choose the default partition from the submit host", "partitions",
  """Pick the default partition from the login node the job was submitted on, for sites with
  separate login nodes per cluster section or architecture.""",
  """
  if job_desc.partition ~= nil or job_desc.alloc_node == nil then return slurm.SUCCESS end
  for prefix, target in pairs(BY_HOST_PREFIX) do
    if job_desc.alloc_node:sub(1, #prefix) == prefix then
      job_desc.partition = target
      return slurm.SUCCESS
    end
  end
  """,
  cfg='BY_HOST_PREFIX = { ["gpu-login"] = "gpu", ["arm-login"] = "long" } -- hostname prefix -> partition',
  tests=[({"alloc_node": "gpu-login02"}, "OK", {"partition": "gpu"}), ({"alloc_node": "login01"}, "OK", {"partition": "@unset"}),
         ({"alloc_node": "gpu-login02", "partition": "batch"}, "OK", {"partition": "batch"})])

J("warn-partition-down", "Warn when a job targets a partition that is down", "partitions",
  """Tell the user at submit time that the partition they chose is not currently starting jobs, so
  they are not left wondering why nothing runs.""",
  """
  for _, name in ipairs(partitions_of(job_desc)) do
    local part = part_list[name]
    if part ~= nil and part.state_up ~= UP then
      note("Partition %s is not starting jobs right now. Your job is queued and will wait until it reopens.", name)
    end
  end
  """,
  cfg="UP = 3 -- PARTITION_UP in slurm.h (SUBMIT and SCHED bits set)",
  tests=[({"partition": "gpu"}, "OK", None, {"msg": "not starting jobs", "parts": {"gpu": {"name": "gpu", "state_up": 1}}}),
         ({"partition": "gpu"}, "OK", None, {"parts": {"gpu": {"name": "gpu", "state_up": 3}}})])

J("route-serial-jobs", "Route single-core jobs to a serial partition", "partitions",
  """Send one-task, one-CPU, one-node jobs to a partition of shared nodes when the user names none,
  keeping them from nibbling at nodes reserved for parallel work.""",
  """
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  if cpu_count(job_desc) == 1 and node_count(job_desc) == 1 and gpu_count(job_desc) == 0 then
    job_desc.partition = SERIAL_PARTITION
  end
  """,
  cfg='SERIAL_PARTITION = "debug" -- shared partition for one-core jobs',
  tests=[({}, "OK", {"partition": "debug"}), ({"num_tasks": 8}, "OK", {"partition": "@unset"}),
         ({"tres_per_job": "gres/gpu:1"}, "OK", {"partition": "@unset"}), ({"partition": "batch"}, "OK", {"partition": "batch"})])

J("route-array-jobs", "Route job arrays to a high-throughput partition", "partitions",
  """Send job arrays to a partition tuned for many small jobs when the user picked none, so
  thousands of array tasks do not slow scheduling for everyone else.""",
  """
  if job_desc.partition == nil and job_desc.array_inx ~= nil then
    job_desc.partition = ARRAY_PARTITION
  end
  """,
  cfg='ARRAY_PARTITION = "batch" -- partition for array work',
  tests=[({"array_inx": "1-1000"}, "OK", {"partition": "batch"}), ({}, "OK", {"partition": "@unset"}),
         ({"array_inx": "1-10", "partition": "gpu"}, "OK", {"partition": "gpu"})])

J("debug-partition-guard", "Keep the debug partition for small test jobs", "partitions",
  """Reject arrays, large task counts and held-open jobs in the debug partition so it stays free for
  the quick tests it exists for.""",
  """
  if not in_partition(job_desc, DEBUG) then return slurm.SUCCESS end
  if job_desc.array_inx ~= nil then
    return reject("Job arrays are not allowed in partition %s.", DEBUG)
  end
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("Partition %s is limited to %d CPUs per job.", DEBUG, MAX_CPUS)
  end
  if job_desc.dependency ~= nil then
    return reject("Jobs with dependencies are not allowed in partition %s.", DEBUG)
  end
  """,
  cfg="""
  DEBUG = "debug" -- partition name
  MAX_CPUS = 32 -- largest job accepted there
  """,
  tests=[({"partition": "debug", "array_inx": "1-5"}, "ERROR"), ({"partition": "debug", "num_tasks": 64}, "ERROR"),
         ({"partition": "debug", "dependency": "afterok:1"}, "ERROR"), ({"partition": "debug", "num_tasks": 4}, "OK"),
         ({"partition": "batch", "array_inx": "1-5"}, "OK")])

J("route-exclusive-jobs", "Route --exclusive jobs to the whole-node partition", "partitions",
  """Move jobs that ask for --exclusive and name no partition to the partition that allocates whole
  nodes, instead of letting them empty out shared nodes.""",
  """
  if job_desc.partition == nil and job_desc.shared == slurm.JOB_SHARED_NONE then
    job_desc.partition = WHOLE_NODE_PARTITION
  end
  """,
  cfg='WHOLE_NODE_PARTITION = "long"',
  tests=[({"shared": 0}, "OK", {"partition": "long"}), ({}, "OK", {"partition": "@unset"}), ({"shared": 0, "partition": "gpu"}, "OK", {"partition": "gpu"})])

J("pick-partition-by-walltime-fit", "Pick the first partition whose MaxTime fits the job", "partitions",
  """Walk an ordered list of partitions and choose the first one whose MaxTime covers the requested
  time limit, using the live partition settings instead of a copy in the script.""",
  """
  local t = job_desc.time_limit
  if job_desc.partition ~= nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(ORDER) do
    local part = part_list[name]
    if part ~= nil and (part.max_time == slurm.INFINITE or (t ~= slurm.INFINITE and t <= part.max_time)) then
      job_desc.partition = name
      return slurm.SUCCESS
    end
  end
  return reject("No partition accepts a time limit that long.")
  """,
  cfg='ORDER = { "debug", "batch", "long" } -- shortest MaxTime first',
  tests=[({"time_limit": 10}, "OK", {"partition": "debug"}), ({"time_limit": 1000}, "OK", {"partition": "batch"}),
         ({"time_limit": 20000}, "OK", {"partition": "long"}), ({"time_limit": 30000}, "ERROR"), ({}, "OK", {"partition": "@unset"})])

J("require-explicit-partition", "Require every job to name a partition", "partitions",
  """Reject jobs that rely on the default partition. On clusters with no sensible default this stops
  GPU and large-memory work from landing on the wrong nodes by accident.""",
  """
  if job_desc.partition == nil then
    local names = {}
    for n in pairs(part_list) do names[#names + 1] = n end
    table.sort(names)
    return reject("Choose a partition with -p. Available to you: %s.", table.concat(names, ", "))
  end
  """,
  tests=[({}, "ERROR", None, {"msg": "batch, bigmem"}), ({"partition": "batch"}, "OK")])

J("add-scavenger-partition", "Add a preemptible partition to requeueable jobs", "partitions",
  """Append the preemptible scavenger partition to jobs that allow requeue, so they can start early
  on idle owner nodes. Jobs that cannot be requeued are left alone.""",
  """
  local names = partitions_of(job_desc)
  if #names ~= 1 or job_desc.requeue ~= 1 then return slurm.SUCCESS end
  if names[1] ~= SCAVENGER then
    job_desc.partition = names[1] .. "," .. SCAVENGER
  end
  """,
  cfg='SCAVENGER = "long" -- preemptible partition name',
  tests=[({"partition": "batch", "requeue": 1}, "OK", {"partition": "batch,long"}), ({"partition": "batch"}, "OK", {"partition": "batch"}),
         ({"partition": "long", "requeue": 1}, "OK", {"partition": "long"})])

J("normalize-partition-case", "Lowercase partition names in submissions", "partitions",
  """Convert the partition name to lower case before Slurm looks it up. Partition names are case
  sensitive, and -p GPU from a user coming from another site otherwise fails.""",
  """
  if job_desc.partition ~= nil and job_desc.partition ~= job_desc.partition:lower() then
    job_desc.partition = job_desc.partition:lower()
  end
  """,
  tests=[({"partition": "GPU"}, "OK", {"partition": "gpu"}), ({"partition": "Batch,Debug"}, "OK", {"partition": "batch,debug"}), ({}, "OK")])

J("route-by-qos", "Choose the partition from the requested QOS", "partitions",
  """Set the partition from the QOS when only a QOS was given. Lets users think in service levels
  (debug, normal, long) while partitions stay an implementation detail.""",
  """
  if job_desc.partition == nil and job_desc.qos ~= nil and BY_QOS[job_desc.qos] then
    job_desc.partition = BY_QOS[job_desc.qos]
  end
  """,
  cfg='BY_QOS = { debug = "debug", long = "long" } -- QOS -> partition',
  tests=[({"qos": "long"}, "OK", {"partition": "long"}), ({"qos": "normal"}, "OK", {"partition": "@unset"}),
         ({"qos": "long", "partition": "batch"}, "OK", {"partition": "batch"})])

J("block-account-in-partition", "Block certain accounts from certain partitions", "partitions",
  """Keep listed accounts out of listed partitions with a clear message, for cases where AllowAccounts
  would need every other account spelled out.""",
  """
  local account = job_desc.account or job_desc.default_account or ""
  for _, name in ipairs(partitions_of(job_desc)) do
    if BLOCKED[name] and BLOCKED[name][account] then
      return reject("Account %s cannot submit to partition %s.", account, name)
    end
  end
  """,
  cfg="""
  BLOCKED = {                       -- partition -> accounts kept out
    gpu = { teaching = true, trial = true },
  }
  """,
  mod="same",
  tests=[({"partition": "gpu", "account": "trial"}, "ERROR"), ({"partition": "gpu", "account": "ai-lab"}, "OK"), ({"partition": "batch", "account": "trial"}, "OK")])

# ---------------------------------------------------------------- accounts
J("require-account", "Require an explicit account on every job", "accounts",
  """Reject jobs submitted without -A. Users with several projects otherwise charge everything to
  their default account and the usage reports are wrong.""",
  """
  if job_desc.account == nil then
    return reject_with(slurm.ESLURM_INVALID_ACCOUNT, "Specify the account to charge with -A <account>.")
  end
  """,
  tests=[({}, "ESLURM_INVALID_ACCOUNT"), ({"account": "proj123"}, "OK")])

J("default-account-by-gid", "Set the account from the primary group id", "accounts",
  """Fill in the account from a table of group ids when none was given, for sites whose accounts
  mirror Unix groups but whose users have no default association set.""",
  """
  if job_desc.account == nil and BY_GID[job_desc.group_id] then
    job_desc.account = BY_GID[job_desc.group_id]
  end
  """,
  cfg='BY_GID = { [2001] = "physics", [2002] = "ai-lab" } -- primary gid -> account',
  tests=[({"group_id": 2001}, "OK", {"account": "physics"}), ({"group_id": 999}, "OK", {"account": "@unset"}),
         ({"group_id": 2001, "account": "x"}, "OK", {"account": "x"})])

J("validate-account-format", "Validate the format of account names", "accounts",
  """Reject account names that do not match the site's naming pattern before they reach accounting,
  with a message showing what a valid name looks like.""",
  """
  local account = job_desc.account
  if account ~= nil and not account:match(PATTERN) then
    return reject_with(slurm.ESLURM_INVALID_ACCOUNT, "'%s' is not a valid account name. Accounts look like %s.", account, EXAMPLE)
  end
  """,
  cfg="""
  PATTERN = "^[a-z][a-z0-9%-]+%d*$" -- Lua pattern an account must match
  EXAMPLE = "proj123" -- shown to the user
  """,
  tests=[({"account": "Proj 123"}, "ESLURM_INVALID_ACCOUNT"), ({"account": "proj123"}, "OK"), ({"account": "ai-lab"}, "OK"), ({}, "OK")])

J("reject-expired-accounts", "Reject jobs charged to expired accounts", "accounts",
  """Refuse submissions against accounts whose end date has passed, from a table of dates in the
  script. The user is told the date and who to contact instead of getting a bare accounting error.""",
  """
  local account = job_desc.account or job_desc.default_account
  local ends = account and EXPIRES[account]
  if ends and os.date("%Y-%m-%d") > ends then
    return reject("Account %s expired on %s. %s", account, ends, CONTACT)
  end
  """,
  cfg="""
  EXPIRES = { trial = "2026-12-31", proj123 = "2027-06-30" } -- account -> last valid day
  CONTACT = "Contact the HPC help desk to renew." -- appended to the message
  """,
  tests=[({"account": "trial"}, "ERROR", None, {"msg": "2026-12-31"}), ({"account": "proj123"}, "OK"), ({"account": "other"}, "OK")],
  caveats=["Dates are compared in the controller's local time zone."])

J("require-qos", "Require an explicit QOS on every job", "accounts",
  """Reject jobs submitted without --qos on clusters where the QOS decides priority and charging and
  there is no safe default.""",
  """
  if job_desc.qos == nil then
    return reject_with(slurm.ESLURM_INVALID_QOS, "Specify a QOS with --qos. Yours: %s.", job_desc.assoc_qos or "none found")
  end
  """,
  tests=[({}, "ESLURM_INVALID_QOS"), ({"qos": "normal"}, "OK"), ({"assoc_qos": "normal,long"}, "ESLURM_INVALID_QOS", None, {"msg": "normal,long"})])

J("default-qos-by-partition", "Set the default QOS from the partition", "accounts",
  """Assign a QOS based on the partition when the user gave none, so per-partition limits can live
  in QOS definitions without users having to type two options.""",
  """
  if job_desc.qos ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and BY_PARTITION[name] then job_desc.qos = BY_PARTITION[name] end
  """,
  cfg='BY_PARTITION = { debug = "debug", gpu = "gpu", long = "long" } -- partition -> QOS',
  tests=[({"partition": "gpu"}, "OK", {"qos": "gpu"}), ({}, "OK", {"qos": "@unset"}), ({"partition": "gpu", "qos": "high"}, "OK", {"qos": "high"})])

J("qos-by-time-limit", "Assign a QOS from the job time limit", "accounts",
  """Choose short, normal or long QOS from the time limit when no QOS was requested, so shorter jobs
  get the higher priority their QOS carries automatically.""",
  """
  local t = job_desc.time_limit
  if job_desc.qos ~= nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  if t ~= slurm.INFINITE and t <= SHORT_MAX then job_desc.qos = "short"
  elseif t ~= slurm.INFINITE and t <= NORMAL_MAX then job_desc.qos = "normal"
  else job_desc.qos = "long" end
  """,
  cfg="""
  SHORT_MAX = 60 -- minutes; at or below this the job is "short"
  NORMAL_MAX = 1440 -- minutes; above this the job is "long"
  """,
  tests=[({"time_limit": 30}, "OK", {"qos": "short"}), ({"time_limit": 600}, "OK", {"qos": "normal"}), ({"time_limit": 5000}, "OK", {"qos": "long"}),
         ({"time_limit": INF}, "OK", {"qos": "long"}), ({}, "OK", {"qos": "@unset"}), ({"time_limit": 30, "qos": "x"}, "OK", {"qos": "x"})])

J("explain-qos-not-allowed", "Explain which QOS a user may request", "accounts",
  """Reject a QOS that is not attached to the user's association and list the ones that are. The
  stock error only says the QOS is invalid.""",
  """
  local qos, allowed = job_desc.qos, job_desc.assoc_qos
  if qos == nil or allowed == nil then return slurm.SUCCESS end
  if not contains(split(allowed, ","), qos) then
    return reject_with(slurm.ESLURM_INVALID_QOS, "QOS '%s' is not available to you. You can use: %s.", qos, allowed)
  end
  """,
  tests=[({"qos": "high", "assoc_qos": "normal,long"}, "ESLURM_INVALID_QOS"), ({"qos": "long", "assoc_qos": "normal,long"}, "OK"),
         ({"qos": "high"}, "OK"), ({}, "OK")])

J("block-suspended-associations", "Reject jobs from associations marked suspended", "accounts",
  """Refuse submissions when the association's Comment field contains a keyword such as SUSPENDED.
  Gives administrators an on/off switch per user and account using sacctmgr alone.""",
  """
  local comment = job_desc.assoc_comment
  if comment ~= nil and comment:upper():find(KEYWORD, 1, true) then
    return reject("Submissions for this account are suspended: %s", comment)
  end
  """,
  cfg='KEYWORD = "SUSPENDED" -- looked for in the association comment, case-insensitive',
  tests=[({"assoc_comment": "suspended: over quota, ticket 4411"}, "ERROR"), ({"assoc_comment": "PI: Dr. Lee"}, "OK"), ({}, "OK")])

J("restrict-qos-to-accounts", "Restrict a QOS to listed accounts", "accounts",
  """Allow selected QOS names only for particular accounts from a table in the script, as a quick
  override on top of what the accounting database grants.""",
  """
  local allowed = job_desc.qos and RESTRICTED[job_desc.qos]
  if allowed == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not allowed[account] then
    return reject_with(slurm.ESLURM_INVALID_QOS, "QOS %s is not available to account %s.", job_desc.qos, account)
  end
  """,
  cfg='RESTRICTED = { urgent = { physics = true } } -- QOS -> accounts allowed',
  mod="same",
  tests=[({"qos": "urgent"}, "ESLURM_INVALID_QOS"), ({"qos": "urgent", "account": "physics"}, "OK"), ({"qos": "normal"}, "OK")])

J("require-wckey", "Require a WCKey on every job", "accounts",
  """Reject jobs without --wckey, for sites that use workload characterization keys to split usage
  by grant or work package inside one account.""",
  """
  if job_desc.wckey == nil then
    return reject_with(slurm.ESLURM_INVALID_WCKEY, "Add --wckey=<work package> to your submission.")
  end
  """,
  tests=[({}, "ESLURM_INVALID_WCKEY"), ({"wckey": "wp3"}, "OK")])

J("validate-wckey-format", "Validate the format of WCKeys", "accounts",
  """Check --wckey against a naming pattern so free-text values do not pollute the accounting
  database with hundreds of one-off keys.""",
  """
  local key = job_desc.wckey
  if key ~= nil and not key:match(PATTERN) then
    return reject_with(slurm.ESLURM_INVALID_WCKEY, "WCKey '%s' is not valid. Expected something like %s.", key, EXAMPLE)
  end
  """,
  cfg="""
  PATTERN = "^wp%d+$" -- Lua pattern
  EXAMPLE = "wp12"
  """,
  tests=[({"wckey": "my stuff"}, "ESLURM_INVALID_WCKEY"), ({"wckey": "wp12"}, "OK"), ({}, "OK")])

J("default-wckey-from-account", "Default the WCKey to the account name", "accounts",
  """Set the WCKey to the account name when none is given, so WCKey-based reports have no empty
  rows while users who need a finer key can still set one.""",
  """
  if job_desc.wckey == nil then
    local account = job_desc.account or job_desc.default_account
    if account then job_desc.wckey = account end
  end
  """,
  tests=[({"account": "physics"}, "OK", {"wckey": "physics"}), ({}, "OK", {"wckey": "proj123"}), ({"wckey": "wp1"}, "OK", {"wckey": "wp1"})])

J("normalize-account-case", "Lowercase account names in submissions", "accounts",
  """Convert -A values to lower case. Accounts are stored lower case in the database, and mixed-case
  input from users is a steady source of invalid-account tickets.""",
  """
  if job_desc.account ~= nil and job_desc.account ~= job_desc.account:lower() then
    job_desc.account = job_desc.account:lower()
  end
  """,
  tests=[({"account": "Proj123"}, "OK", {"account": "proj123"}), ({"account": "ai-lab"}, "OK", {"account": "ai-lab"}), ({}, "OK")])

J("limit-high-priority-qos-size", "Limit the size of jobs in a high-priority QOS", "accounts",
  """Accept the high-priority QOS only for jobs under a CPU and time ceiling, so the fast lane stays
  fast and cannot be used to jump the queue with large production runs.""",
  """
  if job_desc.qos ~= FAST_QOS then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("QOS %s is limited to %d CPUs.", FAST_QOS, MAX_CPUS)
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_MINUTES then
    return reject("QOS %s needs --time of %d minutes or less.", FAST_QOS, MAX_MINUTES)
  end
  """,
  cfg="""
  FAST_QOS = "high"
  MAX_CPUS = 64
  MAX_MINUTES = 120
  """,
  mod="""
  if (job_desc.qos or job_rec.qos) == FAST_QOS and job_desc.time_limit ~= slurm.NO_VAL and
     (job_desc.time_limit == slurm.INFINITE or job_desc.time_limit > MAX_MINUTES) then
    return reject("QOS %s needs --time of %d minutes or less.", FAST_QOS, MAX_MINUTES)
  end
  """,
  tests=[({"qos": "high", "num_tasks": 128, "time_limit": 60}, "ERROR"), ({"qos": "high", "time_limit": 600}, "ERROR"),
         ({"qos": "high"}, "ERROR"), ({"qos": "high", "num_tasks": 8, "time_limit": 60}, "OK"), ({"qos": "normal", "num_tasks": 999}, "OK"),
         ({"time_limit": 600}, "ERROR", None, {"rec": {"job_id": 4, "qos": "high"}})])

J("require-comment-for-urgent-qos", "Require a justification for the urgent QOS", "accounts",
  """Accept the urgent QOS only when the job carries a --comment explaining why. The comment ends up
  in accounting, so reviews of urgent usage have something to read.""",
  """
  if job_desc.qos == URGENT_QOS and (job_desc.comment == nil or #job_desc.comment < MIN_LENGTH) then
    return reject("QOS %s needs a reason: add --comment=\\"why this is urgent\\" (at least %d characters).", URGENT_QOS, MIN_LENGTH)
  end
  """,
  cfg="""
  URGENT_QOS = "urgent"
  MIN_LENGTH = 15 -- shortest acceptable justification
  """,
  tests=[({"qos": "urgent"}, "ERROR"), ({"qos": "urgent", "comment": "asap"}, "ERROR"),
         ({"qos": "urgent", "comment": "paper deadline Friday, reviewer runs"}, "OK"), ({"qos": "normal"}, "OK")])

J("account-from-workdir", "Derive the account from the project directory", "accounts",
  """Set the account from the job's working directory when it sits under a project tree such as
  /projects/NAME, so jobs launched from a project's space are charged to that project.""",
  """
  if job_desc.account ~= nil or job_desc.work_dir == nil then return slurm.SUCCESS end
  local project = job_desc.work_dir:match(PATTERN)
  if project then job_desc.account = project end
  """,
  cfg='PATTERN = "^/projects/([%w_%-]+)" -- capture the account name from the path',
  tests=[({"work_dir": "/projects/genomics/run7"}, "OK", {"account": "genomics"}), ({"work_dir": "/home/alice"}, "OK", {"account": "@unset"}),
         ({"work_dir": "/projects/genomics", "account": "physics"}, "OK", {"account": "physics"})],
  caveats=["If the derived name is not a valid account for the user, Slurm rejects the job with an invalid account error."])

J("require-account-matches-workdir", "Require the account to match the project directory", "accounts",
  """Reject jobs run from one project's directory but charged to another project. Catches copied
  scripts that still carry the previous project's -A line.""",
  """
  if job_desc.account == nil or job_desc.work_dir == nil then return slurm.SUCCESS end
  local project = job_desc.work_dir:match(PATTERN)
  if project and project ~= job_desc.account then
    return reject("This job runs in /projects/%s but charges account %s. Fix -A or the directory.", project, job_desc.account)
  end
  """,
  cfg='PATTERN = "^/projects/([%w_%-]+)"',
  tests=[({"work_dir": "/projects/genomics/x", "account": "physics"}, "ERROR"), ({"work_dir": "/projects/genomics/x", "account": "genomics"}, "OK"),
         ({"work_dir": "/home/alice", "account": "physics"}, "OK")])

J("preemptible-qos-requires-requeue", "Make jobs in the preemptible QOS requeueable", "accounts",
  """Turn on requeue for jobs in the preemptible QOS that did not choose. Preempted jobs then go
  back in the queue instead of being cancelled and lost.""",
  """
  if job_desc.qos == SCAVENGER_QOS and job_desc.requeue == slurm.NO_VAL16 then
    job_desc.requeue = 1
  end
  """,
  cfg='SCAVENGER_QOS = "scavenger"',
  tests=[({"qos": "scavenger"}, "OK", {"requeue": 1}), ({"qos": "scavenger", "requeue": 0}, "OK", {"requeue": 0}), ({"qos": "normal"}, "OK", {"requeue": "@unset"})])

J("block-root-account", "Block user jobs charged to the root account", "accounts",
  """Reject jobs from ordinary users that name the root account. It exists on every cluster, carries
  no limits and should only be used by administrators.""",
  """
  if job_desc.account == "root" and uid ~= 0 then
    return reject_with(slurm.ESLURM_INVALID_ACCOUNT, "The root account is for administrators.")
  end
  """,
  mod="same",
  tests=[({"account": "root"}, "ESLURM_INVALID_ACCOUNT"), ({"account": "root"}, "OK", None, {"uid": 0}), ({"account": "proj123"}, "OK")])

J("pick-highest-priority-qos", "Pick the user's highest-priority QOS automatically", "accounts",
  """When no QOS is requested, choose the one with the highest priority among those attached to the
  user's association, using the controller's own QOS priority values.""",
  """
  if job_desc.qos ~= nil or job_desc.assoc_qos == nil then return slurm.SUCCESS end
  local best, best_prio = nil, -1
  for _, name in ipairs(split(job_desc.assoc_qos, ",")) do
    local prio = slurm.get_qos_priority(name)
    if not SKIP[name] and prio > best_prio then best, best_prio = name, prio end
  end
  if best then job_desc.qos = best end
  """,
  cfg="SKIP = { urgent = true } -- QOS names never chosen automatically",
  tests=[({"assoc_qos": "normal,high,urgent"}, "OK", {"qos": "high"}, {"qos_prio": {"normal": 10, "high": 100, "urgent": 1000}}),
         ({"assoc_qos": "normal", "qos": "x"}, "OK", {"qos": "x"}), ({}, "OK", {"qos": "@unset"})],
  caveats=["slurm.get_qos_priority is not present in older Slurm releases; check your version's job_submit.lua example."])

# ---------------------------------------------------------------- priority
J("nice-large-arrays", "Add a nice value to large job arrays", "priority",
  """Lower the priority of big job arrays a little by adding a nice value, so a ten-thousand-task
  array does not sit in front of everyone's single jobs.""",
  """
  if job_desc.array_inx == nil or job_desc.nice ~= slurm.NO_VAL then return slurm.SUCCESS end
  local lo, hi = job_desc.array_inx:match("^(%d+)%-(%d+)")
  if lo and tonumber(hi) - tonumber(lo) + 1 >= BIG_ARRAY then
    job_desc.nice = slurm.NICE_OFFSET + ARRAY_NICE
  end
  """,
  cfg="""
  BIG_ARRAY = 1000 -- tasks
  ARRAY_NICE = 500 -- nice value added
  """,
  tests=[({"array_inx": "1-5000"}, "OK", {"nice": NICE0 + 500}), ({"array_inx": "1-10"}, "OK", {"nice": "@unset"}),
         ({"array_inx": "1-5000", "nice": NICE0 + 5}, "OK", {"nice": NICE0 + 5}), ({}, "OK")])

J("nice-by-job-size", "Scale nice value with job size", "priority",
  """Add a nice value proportional to the CPUs a job requests, nudging small jobs ahead. A blunt
  tool for sites that do not run the multifactor job-size factor.""",
  """
  if job_desc.nice ~= slurm.NO_VAL then return slurm.SUCCESS end
  local nice = math.min(MAX_NICE, math.floor(cpu_count(job_desc) / CPUS_PER_POINT))
  if nice > 0 then job_desc.nice = slurm.NICE_OFFSET + nice end
  """,
  cfg="""
  CPUS_PER_POINT = 16 -- one nice point per this many CPUs
  MAX_NICE = 1000
  """,
  tests=[({"num_tasks": 1600}, "OK", {"nice": NICE0 + 100}), ({"num_tasks": 4}, "OK", {"nice": "@unset"}),
         ({"num_tasks": 999999}, "OK", {"nice": NICE0 + 1000})])

J("nice-by-account", "Apply a nice value by charge account", "priority",
  """Add a fixed nice value to jobs from listed accounts, for example accounts that have used up
  their allocation but are still allowed to run at the back of the queue.""",
  """
  local account = job_desc.account or job_desc.default_account or ""
  local nice = NICE[account]
  if nice and job_desc.nice == slurm.NO_VAL then
    job_desc.nice = slurm.NICE_OFFSET + nice
  end
  """,
  cfg="NICE = { overdrawn = 5000, trial = 200 } -- account -> nice",
  tests=[({"account": "trial"}, "OK", {"nice": NICE0 + 200}), ({"account": "physics"}, "OK", {"nice": "@unset"})])

J("site-factor-by-account", "Set the site priority factor by account", "priority",
  """Set the site factor of the multifactor priority plugin from a table of accounts. A supported
  way to give paying or time-critical projects a fixed priority bump.""",
  """
  local account = job_desc.account or job_desc.default_account or ""
  if FACTOR[account] then job_desc.site_factor = FACTOR[account] end
  """,
  cfg="FACTOR = { physics = 2000, [\"ai-lab\"] = 500 } -- account -> site factor",
  tests=[({"account": "physics"}, "OK", {"site_factor": 2000}), ({"account": "x"}, "OK", {"site_factor": "@unset"})],
  caveats=["Has no effect unless PriorityWeightSite is set in slurm.conf.",
           "A site_factor plugin or later scontrol update can overwrite the value."])

J("site-factor-short-jobs", "Boost short jobs with the site priority factor", "priority",
  """Give jobs under a time threshold a site factor bonus so they move through the queue quickly,
  without defining a separate QOS for them.""",
  """
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and t ~= slurm.INFINITE and t <= SHORT_MINUTES then
    job_desc.site_factor = BONUS
  end
  """,
  cfg="""
  SHORT_MINUTES = 30
  BONUS = 1000 -- site factor for short jobs
  """,
  tests=[({"time_limit": 15}, "OK", {"site_factor": 1000}), ({"time_limit": 600}, "OK", {"site_factor": "@unset"}), ({}, "OK")],
  caveats=["Has no effect unless PriorityWeightSite is set in slurm.conf."])

J("hold-large-jobs-for-review", "Hold very large jobs for administrator review", "priority",
  """Accept jobs above a size threshold but submit them held, and tell the user. An administrator
  looks at the request and releases it with scontrol release.""",
  """
  if node_count(job_desc) >= REVIEW_NODES or cpu_count(job_desc) >= REVIEW_CPUS then
    hold(job_desc)
    note("Jobs this large are reviewed before they run. Your job is held; the HPC team will release it or contact you.")
    info("job_submit: held large job from uid %d for review", uid)
  end
  """,
  cfg="""
  REVIEW_NODES = 64
  REVIEW_CPUS = 4096
  """,
  tests=[({"min_nodes": 100}, "OK", {"priority": 0}), ({"num_tasks": 8000}, "OK", {"priority": 0}), ({"min_nodes": 2}, "OK", {"priority": "@unset"})],
  caveats=["Setting priority 0 from the plugin makes an administrator hold; the user cannot release it themselves."])

J("block-user-priority-option", "Ignore user-supplied --priority values", "priority",
  """Clear --priority values sent by ordinary users while leaving --hold (priority 0) alone. Stops
  confusion where users believe --priority=TOP moved their job up.""",
  """
  local p = job_desc.priority
  if uid ~= 0 and p ~= slurm.NO_VAL and p ~= 0 then
    job_desc.priority = slurm.NO_VAL
    note("--priority can only be set by administrators and was ignored.")
  end
  """,
  tests=[({"priority": 100000}, "OK", {"priority": NV}), ({"priority": 0}, "OK", {"priority": 0}),
         ({"priority": 100000}, "OK", {"priority": 100000}, {"uid": 0}), ({}, "OK")])

J("nice-by-time-limit", "Scale nice value with requested walltime", "priority",
  """Add nice points in proportion to the hours requested, so that among otherwise equal jobs the
  shorter ones go first.""",
  """
  local t = job_desc.time_limit
  if job_desc.nice ~= slurm.NO_VAL or t == slurm.NO_VAL then return slurm.SUCCESS end
  local hours = MAX_HOURS
  if t ~= slurm.INFINITE then hours = math.min(MAX_HOURS, math.floor(t / 60)) end
  if hours > 0 then job_desc.nice = slurm.NICE_OFFSET + hours * NICE_PER_HOUR end
  """,
  cfg="""
  NICE_PER_HOUR = 2
  MAX_HOURS = 168 -- stop counting after a week
  """,
  tests=[({"time_limit": 600}, "OK", {"nice": NICE0 + 20}), ({"time_limit": INF}, "OK", {"nice": NICE0 + 336}), ({"time_limit": 30}, "OK", {"nice": "@unset"})])

J("site-factor-from-qos-priority", "Copy QOS priority into the site factor", "priority",
  """Set the site factor to a multiple of the job's QOS priority. Handy when you want QOS to count
  twice as much for one class of job without retuning PriorityWeightQOS for everyone.""",
  """
  local qos = job_desc.qos or job_desc.default_qos
  if qos == nil then return slurm.SUCCESS end
  local prio = slurm.get_qos_priority(qos)
  if prio > 0 then job_desc.site_factor = prio * MULTIPLIER end
  """,
  cfg="MULTIPLIER = 10",
  tests=[({"qos": "high"}, "OK", {"site_factor": 1000}, {"qos_prio": {"high": 100}}), ({"qos": "low"}, "OK", {"site_factor": "@unset"}), ({}, "OK")],
  caveats=["Has no effect unless PriorityWeightSite is set in slurm.conf."])

J("site-factor-debug-partition", "Boost jobs in the debug partition", "priority",
  """Give jobs in the debug partition a site factor bonus so test jobs start promptly even when the
  partition shares nodes with production work.""",
  """
  if in_partition(job_desc, DEBUG) then job_desc.site_factor = BONUS end
  """,
  cfg="""
  DEBUG = "debug"
  BONUS = 5000
  """,
  tests=[({"partition": "debug"}, "OK", {"site_factor": 5000}), ({"partition": "batch"}, "OK", {"site_factor": "@unset"})],
  caveats=["Has no effect unless PriorityWeightSite is set in slurm.conf."])

J("hold-jobs-for-listed-users", "Submit jobs from listed users in held state", "priority",
  """Hold every job from users named in a file, for example new accounts waiting for training or
  users under investigation. Edit the file; no reconfigure is needed.""",
  """
  local held = read_list(HOLD_FILE)
  if held and held[job_desc.user_name or ""] then
    hold(job_desc)
    note("Your jobs are currently held by the HPC team. Please contact support.")
  end
  """,
  cfg='HOLD_FILE = "/etc/slurm/held_users" -- one user name per line',
  tests=[({"user_name": "bob"}, "OK", {"priority": 0}, {"files": {"/etc/slurm/held_users": "# held\nbob\ncarol\n"}}),
         ({"user_name": "alice"}, "OK", {"priority": "@unset"}, {"files": {"/etc/slurm/held_users": "bob\n"}}), ({}, "OK")],
  caveats=["The file is read on every submission. Keep it small and on local disk, never on a network filesystem."])

J("cap-user-nice", "Cap how much nice a user can add", "priority",
  """Limit user-supplied positive nice values. Extremely large values are sometimes used to park jobs
  forever, which leaves dead entries in the queue.""",
  """
  local n = job_desc.nice
  if n ~= slurm.NO_VAL and n - slurm.NICE_OFFSET > MAX_NICE then
    job_desc.nice = slurm.NICE_OFFSET + MAX_NICE
  end
  """,
  cfg="MAX_NICE = 10000",
  tests=[({"nice": NICE0 + 2000000}, "OK", {"nice": NICE0 + 10000}), ({"nice": NICE0 + 50}, "OK", {"nice": NICE0 + 50}), ({}, "OK")])

J("deprioritize-gpu-hoarding", "Add nice to jobs asking for many GPUs", "priority",
  """Add a nice value that grows with the number of GPUs requested, so one-GPU jobs are not stuck
  behind a wall of eight-GPU submissions from a single group.""",
  """
  local gpus = gpu_count(job_desc)
  if gpus > FREE_GPUS and job_desc.nice == slurm.NO_VAL then
    job_desc.nice = slurm.NICE_OFFSET + (gpus - FREE_GPUS) * NICE_PER_GPU
  end
  """,
  cfg="""
  FREE_GPUS = 1 -- no penalty up to this many
  NICE_PER_GPU = 100
  """,
  tests=[({"tres_per_job": "gres/gpu:8"}, "OK", {"nice": NICE0 + 700}), ({"tres_per_job": "gres/gpu:1"}, "OK", {"nice": "@unset"}), ({}, "OK")])
