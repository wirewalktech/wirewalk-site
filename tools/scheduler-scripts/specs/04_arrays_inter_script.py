NV = "@slurm.NO_VAL"
INF = "@slurm.INFINITE"
SH = "#!/bin/bash\n"

J("cap-array-size", "Cap the number of tasks in a job array", "arrays-deps",
  """Reject job arrays with more tasks than a site limit, with a message that says how many were
  asked for. Tighter and clearer than relying on MaxArraySize alone.""",
  """
  local count = array_size(job_desc.array_inx)
  if count and count > MAX_TASKS then
    return reject("This array has %d tasks; the limit is %d. Split it or pack several runs into each task.", count, MAX_TASKS)
  end
  """,
  cfg="MAX_TASKS = 10000 -- tasks per array",
  tests=[({"array_inx": "0-19999"}, "ERROR"), ({"array_inx": "1-10000"}, "OK"), ({"array_inx": "1-100000:10"}, "OK"),
         ({"array_inx": "1,2,3"}, "OK"), ({}, "OK")])

J("require-array-throttle", "Require a concurrency limit on large arrays", "arrays-deps",
  """Reject arrays above a size threshold unless they set a throttle (the %N suffix). Unthrottled
  arrays can flood a filesystem or a license server the moment they start.""",
  """
  local count, throttle = array_size(job_desc.array_inx)
  if count and count >= BIG_ARRAY and not throttle then
    return reject("Arrays of %d or more tasks must set a limit on simultaneous tasks, for example --array=%s%%%d.",
                  BIG_ARRAY, job_desc.array_inx, SUGGESTED)
  end
  """,
  cfg="""
  BIG_ARRAY = 500 -- arrays this large need a throttle
  SUGGESTED = 50 -- throttle shown in the hint
  """,
  tests=[({"array_inx": "1-1000"}, "ERROR", None, {"msg": "1-1000%50"}), ({"array_inx": "1-1000%100"}, "OK"), ({"array_inx": "1-100"}, "OK"), ({}, "OK")])

J("add-default-array-throttle", "Add a default throttle to unthrottled arrays", "arrays-deps",
  """Append a concurrency limit to any array that has none, so large arrays ramp gently by default
  while users who set their own %N keep it.""",
  """
  local count, throttle = array_size(job_desc.array_inx)
  if count and count > DEFAULT_THROTTLE and not throttle then
    job_desc.array_inx = job_desc.array_inx .. "%" .. DEFAULT_THROTTLE
    note("Array limited to %d tasks at a time. Set your own with --array=...%%N.", DEFAULT_THROTTLE)
  end
  """,
  cfg="DEFAULT_THROTTLE = 100 -- simultaneous tasks",
  tests=[({"array_inx": "1-1000"}, "OK", {"array_inx": "1-1000%100"}), ({"array_inx": "1-1000%5"}, "OK", {"array_inx": "1-1000%5"}),
         ({"array_inx": "1-50"}, "OK", {"array_inx": "1-50"}), ({}, "OK")])

J("cap-array-throttle", "Cap the array throttle value", "arrays-deps",
  """Lower an array's %N throttle when it is above the site maximum. Users keep control of
  concurrency below the cap, and nobody can ask for ten thousand tasks at once.""",
  """
  local count, throttle = array_size(job_desc.array_inx)
  if count and throttle and throttle > MAX_THROTTLE then
    job_desc.array_inx = job_desc.array_inx:gsub("%%%d+$", "%%" .. MAX_THROTTLE)
    note("Array throttle reduced from %d to %d.", throttle, MAX_THROTTLE)
  end
  """,
  cfg="MAX_THROTTLE = 200 -- simultaneous tasks",
  tests=[({"array_inx": "1-5000%1000"}, "OK", {"array_inx": "1-5000%200"}), ({"array_inx": "1-5000%20"}, "OK", {"array_inx": "1-5000%20"}), ({}, "OK")])

J("cap-array-max-index", "Reject array indexes above MaxArraySize", "arrays-deps",
  """Check the highest array index against MaxArraySize and explain the limit. Users are often
  surprised that --array=100000-100010 fails even though it has only eleven tasks.""",
  """
  local spec = job_desc.array_inx
  if spec == nil then return slurm.SUCCESS end
  local top = 0
  for n in spec:gsub("%%%d+$", ""):gmatch("%d+") do
    if tonumber(n) > top then top = tonumber(n) end
  end
  if top >= MAX_ARRAY_SIZE then
    return reject("Array index %d is too high. Indexes must be below %d no matter how many tasks there are.", top, MAX_ARRAY_SIZE)
  end
  """,
  cfg="MAX_ARRAY_SIZE = 1001 -- MaxArraySize from slurm.conf",
  tests=[({"array_inx": "100000-100010"}, "ERROR"), ({"array_inx": "0-1000"}, "OK"), ({"array_inx": "0-1001%5"}, "ERROR"), ({}, "OK")],
  caveats=["A step value counts as an index in this simple scan, so --array=0-10:5000 is rejected too."])

J("cap-array-task-time", "Cap the time limit of array tasks", "arrays-deps",
  """Require array tasks to be short. Arrays are for many small pieces of work; long tasks multiplied
  by thousands turn into a reservation of the whole cluster.""",
  """
  if job_desc.array_inx == nil then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_TASK_MINUTES then
    return reject("Array tasks must set --time of %s or less.", fmt_time(MAX_TASK_MINUTES))
  end
  """,
  cfg="MAX_TASK_MINUTES = 720",
  tests=[({"array_inx": "1-10", "time_limit": 1000}, "ERROR"), ({"array_inx": "1-10"}, "ERROR"), ({"array_inx": "1-10", "time_limit": 60}, "OK"), ({"time_limit": 5000}, "OK")])

J("cap-array-total-cpus", "Cap total CPUs across a job array", "arrays-deps",
  """Limit tasks multiplied by CPUs per task for a whole array, taking the throttle into account
  when one is set, so an array cannot claim more cores at once than policy allows.""",
  """
  local count, throttle = array_size(job_desc.array_inx)
  if not count then return slurm.SUCCESS end
  local at_once = math.min(count, throttle or count)
  local cpus = at_once * cpu_count(job_desc)
  if cpus > MAX_CPUS then
    return reject("This array could run on %d CPUs at once; the limit is %d. Add or lower the %%N throttle.", cpus, MAX_CPUS)
  end
  """,
  cfg="MAX_CPUS = 2000 -- simultaneous CPUs per array",
  tests=[({"array_inx": "1-1000", "cpus_per_task": 8}, "ERROR"), ({"array_inx": "1-1000%100", "cpus_per_task": 8}, "OK"), ({"array_inx": "1-10"}, "OK"), ({}, "OK")])

J("validate-dependency-syntax", "Validate --dependency strings at submit time", "arrays-deps",
  """Check the dependency expression for unknown keywords and malformed job ids and reject it with
  an example. Catches afterok=123 and similar mistakes with a readable message.""",
  """
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for term in dep:gmatch("[^,?]+") do
    local kind, rest = term:match("^(%a+):?(.*)$")
    if kind == nil or not KINDS[kind] then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Cannot read dependency '%s'. Example: --dependency=afterok:12345", term)
    end
    if kind ~= "singleton" then
      if rest == "" then return reject_with(slurm.ESLURM_DEPENDENCY, "Dependency '%s' needs a job id.", term) end
      for id in rest:gmatch("[^:]+") do
        if not id:match("^%d+[_%d%+]*$") then
          return reject_with(slurm.ESLURM_DEPENDENCY, "'%s' in dependency '%s' is not a job id.", id, term)
        end
      end
    end
  end
  """,
  cfg="""
  KINDS = { after = true, afterany = true, afterburstbuffer = true, aftercorr = true,
            afternotok = true, afterok = true, singleton = true }
  """,
  tests=[({"dependency": "afterok=123"}, "ESLURM_DEPENDENCY"), ({"dependency": "afterok:abc"}, "ESLURM_DEPENDENCY"),
         ({"dependency": "afterok:"}, "ESLURM_DEPENDENCY"), ({"dependency": "afterok:123:124,afterany:99_4"}, "OK"),
         ({"dependency": "singleton"}, "OK"), ({"dependency": "after:123+5"}, "OK"), ({}, "OK")])

J("cap-dependency-count", "Limit how many jobs one job may depend on", "arrays-deps",
  """Reject dependency lists longer than a set number of job ids. Very long lists are expensive for
  the scheduler to re-evaluate on every pass.""",
  """
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  local ids = 0
  for _ in dep:gmatch("%d+[_%d]*") do ids = ids + 1 end
  if ids > MAX_DEPENDENCIES then
    return reject("%d job ids in --dependency; at most %d are allowed. Use a job array or singleton instead.", ids, MAX_DEPENDENCIES)
  end
  """,
  cfg="MAX_DEPENDENCIES = 50",
  tests=[({"dependency": "afterok:" + ":".join(str(i) for i in range(100, 160))}, "ERROR"), ({"dependency": "afterok:1:2:3"}, "OK"), ({}, "OK")])

J("kill-jobs-with-invalid-dependency", "Cancel jobs whose dependency can never be met", "arrays-deps",
  """Set the kill-on-invalid-dependency flag on every job with a dependency, unless the user chose
  otherwise. Jobs waiting on a failed parent are cancelled instead of pending forever.""",
  """
  if job_desc.dependency ~= nil and not has_bit(job_desc.bitflags, slurm.NO_KILL_INV_DEP) then
    job_desc.bitflags = set_bit(job_desc.bitflags, slurm.KILL_INV_DEP)
  end
  """,
  tests=[({"dependency": "afterok:5"}, "OK", {"bitflags": 1}), ({"dependency": "afterok:5", "bitflags": 2}, "OK", {"bitflags": 2}), ({}, "OK", {"bitflags": "@unset"})])

J("restrict-dependency-types", "Allow only selected dependency types", "arrays-deps",
  """Accept only the dependency keywords the site supports and reject the rest by name, for example
  to keep aftercorr or singleton out of a cluster where they caused scheduling trouble.""",
  """
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for term in dep:gmatch("[^,?]+") do
    local kind = term:match("^(%a+)")
    if kind and not ALLOWED[kind] then
      return reject("Dependency type '%s' is not enabled here. Allowed: %s.", kind, ALLOWED_NAMES)
    end
  end
  """,
  cfg="""
  ALLOWED = { afterok = true, afterany = true, afternotok = true, after = true }
  ALLOWED_NAMES = "after, afterany, afternotok, afterok"
  """,
  tests=[({"dependency": "singleton"}, "ERROR"), ({"dependency": "afterok:1,aftercorr:2"}, "ERROR"), ({"dependency": "afterok:1?afterany:2"}, "OK"), ({}, "OK")])

J("reject-dependency-on-missing-job", "Reject dependencies on jobs that do not exist", "arrays-deps",
  """Look each dependency job id up in the controller's job table and reject ids it has never heard
  of, which are usually typos or jobs that were purged long ago.""",
  """
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for id in dep:gmatch(":(%d+)") do
    if slurm.jobs[id] == nil then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Job %s in --dependency is not in the queue (finished long ago, or a typo).", id)
    end
  end
  """,
  tests=[({"dependency": "afterok:500"}, "OK", None, {"jobs": {500: {"job_id": 500, "user_id": 1000}}}),
         ({"dependency": "afterok:501"}, "ESLURM_DEPENDENCY", None, {"jobs": {500: {"job_id": 500}}}), ({}, "OK")],
  caveats=["Jobs that completed and passed MinJobAge are gone from the table; Slurm itself treats those dependencies as satisfied.",
           "slurm.jobs is rebuilt when jobs change, which costs time on controllers with very large queues."])

J("dependency-same-user-only", "Allow dependencies only on your own jobs", "arrays-deps",
  """Reject a dependency on another user's job. It is rarely intended and lets one user's cancelled
  job strand someone else's work.""",
  """
  local dep = job_desc.dependency
  if dep == nil or uid == 0 then return slurm.SUCCESS end
  for id in dep:gmatch(":(%d+)") do
    local other = slurm.jobs[id]
    if other ~= nil and other.user_id ~= job_desc.user_id then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Job %s belongs to another user; you can only depend on your own jobs.", id)
    end
  end
  """,
  tests=[({"dependency": "afterok:500"}, "ESLURM_DEPENDENCY", None, {"jobs": {500: {"job_id": 500, "user_id": 2222}}}),
         ({"dependency": "afterok:500"}, "OK", None, {"jobs": {500: {"job_id": 500, "user_id": 1000}}}), ({}, "OK")])

J("reject-unparseable-array-spec", "Reject malformed --array specifications", "arrays-deps",
  """Validate the array specification and reject reversed ranges, zero steps and stray characters
  with an example of the correct form.""",
  """
  if job_desc.array_inx ~= nil and array_size(job_desc.array_inx) == nil then
    return reject("Cannot read --array=%s. Examples: 0-99, 1,3,5, 0-100:10, 0-999%%20.", job_desc.array_inx)
  end
  """,
  tests=[({"array_inx": "10-1"}, "ERROR"), ({"array_inx": "1-10:0"}, "ERROR"), ({"array_inx": "a-b"}, "ERROR"),
         ({"array_inx": "0-100:10%4"}, "OK"), ({}, "OK")])

J("warn-single-task-array", "Point out arrays with a single task", "arrays-deps",
  """Accept but flag an array that has exactly one task. Usually a loop variable was empty and the
  user meant a range.""",
  """
  local count = array_size(job_desc.array_inx)
  if count == 1 then
    note("--array=%s has only one task. If you meant a range, write it as first-last.", job_desc.array_inx)
  end
  """,
  tests=[({"array_inx": "7"}, "OK", None, {"msg": "only one task"}), ({"array_inx": "1-7"}, "OK"), ({}, "OK")])

# -------------------------------------------------------------- interactive
J("cap-interactive-time", "Cap the time limit of interactive jobs", "interactive",
  """Limit salloc and srun sessions to a few hours. Interactive allocations that are forgotten in a
  terminal tab hold resources while doing nothing.""",
  """
  if is_batch(job_desc) then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_MINUTES) then
    return reject("Interactive sessions are limited to %s. Use sbatch for longer work.", fmt_time(MAX_MINUTES))
  end
  """,
  cfg="MAX_MINUTES = 480",
  tests=[({"time_limit": 1000}, "ERROR"), ({"time_limit": 240}, "OK"), ({"time_limit": 1000, "script": SH}, "OK"), ({}, "OK")])

J("default-interactive-time", "Set a short default time for interactive jobs", "interactive",
  """Give interactive sessions a short default time limit when none is set, instead of the partition
  default meant for batch jobs.""",
  """
  if not is_batch(job_desc) and job_desc.time_limit == slurm.NO_VAL then
    job_desc.time_limit = DEFAULT_MINUTES
  end
  """,
  cfg="DEFAULT_MINUTES = 60",
  tests=[({}, "OK", {"time_limit": 60}), ({"script": SH}, "OK", {"time_limit": "@unset"}), ({"time_limit": 5}, "OK", {"time_limit": 5})])

J("cap-interactive-cpus", "Cap CPUs for interactive jobs", "interactive",
  """Keep interactive sessions small by rejecting those that ask for more than a handful of CPUs.
  Large allocations should go through the batch queue.""",
  """
  if not is_batch(job_desc) and cpu_count(job_desc) > MAX_CPUS then
    return reject("Interactive sessions are limited to %d CPUs. Submit larger work with sbatch.", MAX_CPUS)
  end
  """,
  cfg="MAX_CPUS = 16",
  tests=[({"num_tasks": 64}, "ERROR"), ({"num_tasks": 8}, "OK"), ({"num_tasks": 64, "script": SH}, "OK")])

J("cap-interactive-gpus", "Limit interactive jobs to one GPU", "interactive",
  """Allow interactive GPU sessions for debugging but cap them at a small GPU count, since an
  interactive shell keeps its GPUs allocated even while the user is reading documentation.""",
  """
  if not is_batch(job_desc) and gpu_count(job_desc) > MAX_GPUS then
    return reject("Interactive sessions may use at most %d GPU(s).", MAX_GPUS)
  end
  """,
  cfg="MAX_GPUS = 1",
  tests=[({"tres_per_job": "gres/gpu:4"}, "ERROR"), ({"tres_per_job": "gres/gpu:1"}, "OK"), ({"tres_per_job": "gres/gpu:4", "script": SH}, "OK")])

J("route-interactive-jobs", "Route interactive jobs to an interactive partition", "interactive",
  """Send salloc and srun sessions to the partition set aside for them when the user named none, so
  they start quickly and stay off production nodes.""",
  """
  if not is_batch(job_desc) and job_desc.partition == nil then
    job_desc.partition = INTERACTIVE_PARTITION
  end
  """,
  cfg='INTERACTIVE_PARTITION = "debug"',
  tests=[({}, "OK", {"partition": "debug"}), ({"script": SH}, "OK", {"partition": "@unset"}), ({"partition": "gpu"}, "OK", {"partition": "gpu"})])

J("block-interactive-in-batch-partitions", "Block interactive jobs in batch-only partitions", "interactive",
  """Reject salloc and srun allocations in partitions reserved for batch work and name the partition
  meant for interactive use.""",
  """
  if is_batch(job_desc) then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if BATCH_ONLY[name] then
      return reject("Partition %s only takes sbatch jobs. For an interactive session use -p %s.", name, INTERACTIVE_PARTITION)
    end
  end
  """,
  cfg="""
  BATCH_ONLY = { long = true, bigmem = true }
  INTERACTIVE_PARTITION = "debug"
  """,
  tests=[({"partition": "long"}, "ERROR"), ({"partition": "long", "script": SH}, "OK"), ({"partition": "debug"}, "OK")])

J("block-batch-in-interactive-partition", "Block batch jobs in the interactive partition", "interactive",
  """Reject sbatch submissions to the interactive partition so it is not filled with batch work that
  makes people wait for a shell.""",
  """
  if is_batch(job_desc) and in_partition(job_desc, INTERACTIVE_PARTITION) then
    return reject("Partition %s is for interactive sessions (salloc, srun). Submit batch jobs elsewhere.", INTERACTIVE_PARTITION)
  end
  """,
  cfg='INTERACTIVE_PARTITION = "debug"',
  tests=[({"partition": "debug", "script": SH}, "ERROR"), ({"partition": "debug"}, "OK"), ({"partition": "batch", "script": SH}, "OK")])

J("interactive-qos", "Put interactive jobs under an interactive QOS", "interactive",
  """Assign a dedicated QOS to interactive sessions that did not pick one. Per-user limits such as
  one running session then live in that QOS.""",
  """
  if not is_batch(job_desc) and job_desc.qos == nil then
    job_desc.qos = INTERACTIVE_QOS
  end
  """,
  cfg='INTERACTIVE_QOS = "interactive" -- e.g. created with MaxJobsPerUser=2',
  tests=[({}, "OK", {"qos": "interactive"}), ({"script": SH}, "OK", {"qos": "@unset"}), ({"qos": "high"}, "OK", {"qos": "high"})])

J("cap-interactive-nodes", "Limit interactive jobs to one node", "interactive",
  """Reject interactive allocations spanning several nodes. Multi-node interactive debugging is a
  special case that can be granted through a reservation instead.""",
  """
  if not is_batch(job_desc) and node_count(job_desc) > MAX_NODES then
    return reject("Interactive sessions are limited to %d node(s).", MAX_NODES)
  end
  """,
  cfg="MAX_NODES = 1",
  tests=[({"min_nodes": 4}, "ERROR"), ({"min_nodes": 1}, "OK"), ({"min_nodes": 4, "script": SH}, "OK")])

J("interactive-priority-boost", "Boost the priority of interactive jobs", "interactive",
  """Give interactive sessions a site factor bonus so a person waiting at a prompt gets nodes ahead
  of batch jobs that can wait.""",
  """
  if not is_batch(job_desc) then job_desc.site_factor = BONUS end
  """,
  cfg="BONUS = 10000",
  tests=[({}, "OK", {"site_factor": 10000}), ({"script": SH}, "OK", {"site_factor": "@unset"})],
  caveats=["Has no effect unless PriorityWeightSite is set. Pair it with a size cap or people will use salloc to jump the queue."])

J("block-interactive-exclusive", "Reject --exclusive on interactive jobs", "interactive",
  """Refuse --exclusive for salloc and srun sessions. A whole node held by an idle shell is the most
  expensive way to read a man page.""",
  """
  if not is_batch(job_desc) and job_desc.shared == slurm.JOB_SHARED_NONE then
    return reject("--exclusive is not available for interactive sessions.")
  end
  """,
  tests=[({"shared": 0}, "ERROR"), ({"shared": 0, "script": SH}, "OK"), ({}, "OK")])

J("require-interactive-time", "Require a time limit on interactive jobs", "interactive",
  """Insist that interactive sessions state how long they need, even where batch jobs may use the
  partition default.""",
  """
  if not is_batch(job_desc) and job_desc.time_limit == slurm.NO_VAL then
    return reject("Interactive sessions must set --time, for example: salloc --time=1:00:00")
  end
  """,
  tests=[({}, "ERROR"), ({"time_limit": 60}, "OK"), ({"script": SH}, "OK")])

J("cap-interactive-memory", "Cap memory for interactive jobs", "interactive",
  """Limit per-node memory for interactive sessions so exploratory work cannot take a large-memory
  node away from the batch jobs queued for it.""",
  """
  if is_batch(job_desc) then return slurm.SUCCESS end
  local mem, per_cpu = mem_mb(job_desc)
  if mem and per_cpu then mem = mem * cpu_count(job_desc) end
  if mem and mem > MAX_MB then
    return reject("Interactive sessions are limited to %d GB of memory.", math.floor(MAX_MB / 1024))
  end
  """,
  cfg="MAX_MB = 64 * 1024",
  tests=[({"min_mem_per_node": 200000}, "ERROR"), ({"min_mem_per_cpu": 8000, "num_tasks": 16}, "ERROR"),
         ({"min_mem_per_node": 8000}, "OK"), ({"min_mem_per_node": 200000, "script": SH}, "OK")])

J("interactive-no-requeue", "Turn off requeue for interactive jobs", "interactive",
  """Mark interactive allocations as not requeueable. A requeued salloc session has no terminal to
  come back to and only confuses the user.""",
  """
  if not is_batch(job_desc) and job_desc.requeue == slurm.NO_VAL16 then
    job_desc.requeue = 0
  end
  """,
  tests=[({}, "OK", {"requeue": 0}), ({"script": SH}, "OK", {"requeue": "@unset"})])

J("block-interactive-from-compute-nodes", "Block nested allocations from compute nodes", "interactive",
  """Reject interactive allocations requested from a compute node. Nested salloc sessions started
  inside another job are a common cause of orphaned allocations.""",
  """
  local host = job_desc.alloc_node
  if not is_batch(job_desc) and host ~= nil and host:match(COMPUTE_PATTERN) then
    return reject("Start interactive sessions from a login node, not from inside another job (%s).", host)
  end
  """,
  cfg='COMPUTE_PATTERN = "^node%d+" -- Lua pattern matching compute node hostnames',
  tests=[({"alloc_node": "node017"}, "ERROR"), ({"alloc_node": "login01"}, "OK"), ({"alloc_node": "node017", "script": SH}, "OK")])

# ------------------------------------------------------------ script checks
J("require-shebang", "Require a shebang line in batch scripts", "script-checks",
  """Reject batch scripts whose first line is not an interpreter line. sbatch refuses some of these
  itself, but scripts submitted through the REST API or wrappers get through.""",
  """
  if is_batch(job_desc) and not job_desc.script:match("^#!%s*/") then
    return reject("The first line of a batch script must name an interpreter, for example #!/bin/bash")
  end
  """,
  tests=[({"script": "echo hi\n"}, "ERROR"), ({"script": "#!/bin/bash\necho hi\n"}, "OK"), ({"script": "#! /usr/bin/env python3\n"}, "OK"), ({}, "OK")])

J("reject-crlf-scripts", "Reject batch scripts with Windows line endings", "script-checks",
  """Reject scripts containing carriage returns. Files edited on Windows fail at run time with
  baffling errors such as a bad interpreter or a command named with a trailing ^M.""",
  """
  if is_batch(job_desc) and job_desc.script:find("\\r\\n", 1, true) then
    return reject("Your script has Windows line endings. Convert it with: dos2unix <script>")
  end
  """,
  tests=[({"script": "#!/bin/bash\r\necho hi\r\n"}, "ERROR"), ({"script": "#!/bin/bash\necho hi\n"}, "OK"), ({}, "OK")])

J("reject-empty-script", "Reject batch scripts with no commands", "script-checks",
  """Reject scripts that contain only comments and blank lines. They start, exit at once with
  success, and leave the user puzzled about missing output.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and line:match("%S") then return slurm.SUCCESS end
  end
  return reject("Your batch script has no commands, only comments. Nothing would run.")
  """,
  tests=[({"script": "#!/bin/bash\n#SBATCH -t 10\n\n# todo\n"}, "ERROR"), ({"script": "#!/bin/bash\nhostname\n"}, "OK"), ({}, "OK")])

J("warn-late-sbatch-directives", "Warn about #SBATCH lines after the first command", "script-checks",
  """Tell the user when #SBATCH lines appear below the first command. sbatch stops reading
  directives there, so those options are silently ignored.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local seen_command = false
  for line in script_lines(job_desc) do
    if line:match("^#SBATCH") then
      if seen_command then
        note("Ignored directive: '%s' comes after the first command. Move all #SBATCH lines to the top.", line)
        return slurm.SUCCESS
      end
    elseif line:match("%S") and not line:match("^%s*#") then
      seen_command = true
    end
  end
  """,
  tests=[({"script": "#!/bin/bash\nmodule load x\n#SBATCH --time=10\n"}, "OK", None, {"msg": "Ignored directive"}),
         ({"script": "#!/bin/bash\n#SBATCH --time=10\nmodule load x\n"}, "OK"), ({}, "OK")])

J("block-patterns-in-script", "Block batch scripts containing banned patterns", "script-checks",
  """Reject scripts that match any entry in a list of Lua patterns, each with its own explanation.
  A general tool for site rules such as no ssh to compute nodes or no nohup.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") then
      for _, rule in ipairs(BANNED) do
        if line:match(rule.pattern) then
          return reject("Not allowed in batch scripts: %s (line: %s)", rule.why, line)
        end
      end
    end
  end
  """,
  cfg="""
  BANNED = {
    { pattern = "%f[%w]nohup%f[%W]", why = "nohup; the job is already detached" },
    { pattern = "%f[%w]sudo%f[%W]",  why = "sudo is not available on compute nodes" },
    { pattern = "%f[%w]ssh%s+node",  why = "ssh to compute nodes; use srun" },
  }
  """,
  tests=[({"script": "#!/bin/bash\nnohup ./run &\n"}, "ERROR"), ({"script": "#!/bin/bash\nssh node12 hostname\n"}, "ERROR"),
         ({"script": "#!/bin/bash\n# nohup is bad\n./run\n"}, "OK"), ({}, "OK")])

J("warn-mpirun-use-srun", "Suggest srun when a script calls mpirun", "script-checks",
  """Print a hint when the script launches MPI with mpirun or mpiexec on a cluster where srun is the
  supported launcher with proper binding and accounting.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and (line:match("%f[%w]mpirun%f[%W]") or line:match("%f[%w]mpiexec%f[%W]")) then
      note("This script uses mpirun. On this cluster 'srun ./program' gives correct task binding and per-step accounting.")
      break
    end
  end
  """,
  tests=[({"script": "#!/bin/bash\nmpirun -np 8 ./a.out\n"}, "OK", None, {"msg": "srun"}), ({"script": "#!/bin/bash\nsrun ./a.out\n"}, "OK"), ({}, "OK")])

J("cap-script-size", "Cap the size of batch scripts", "script-checks",
  """Reject very large batch scripts, which usually have data pasted into them. The script is stored
  in controller memory and in the state save for as long as the job exists.""",
  """
  if is_batch(job_desc) and #job_desc.script > MAX_BYTES then
    return reject("Batch script is %d KB; the limit is %d KB. Keep data in files, not in the script.",
                  math.floor(#job_desc.script / 1024), math.floor(MAX_BYTES / 1024))
  end
  """,
  cfg="MAX_BYTES = 256 * 1024",
  tests=[({"script": "#!/bin/bash\n" + "x" * 300000}, "ERROR"), ({"script": "#!/bin/bash\nhostname\n"}, "OK"), ({}, "OK")])

J("reject-binary-script", "Reject binaries submitted as batch scripts", "script-checks",
  """Reject a compiled executable passed to sbatch in place of a script. It is a frequent beginner
  mistake and the run-time error does not explain it.""",
  """
  if is_batch(job_desc) and (job_desc.script:sub(1, 4) == "\\127ELF" or job_desc.script:find("\\0", 1, true)) then
    return reject("That looks like a compiled program, not a script. Put the command in a shell script or use --wrap.")
  end
  """,
  tests=[({"script": "\x7fELF\x02\x01\x01"}, "ERROR"), ({"script": "#!/bin/bash\nunzip data.zip\n"}, "OK"), ({"script": "#!/bin/bash\nx\x00y"}, "ERROR"), ({}, "OK")])

J("warn-malformed-sbatch-lines", "Warn about mistyped #SBATCH directive lines", "script-checks",
  """Spot lines that were clearly meant as directives but will be treated as comments, such as
  '# SBATCH', '#sbatch' or '#SBATCH--time', and tell the user which line to fix.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    local bad = line:match("^#%s+SBATCH%s") or line:match("^#[Ss]batch%s") or line:match("^#sBATCH") or
                line:match("^#SBATCH%-") or line:match("^##SBATCH%s+%-")
    if bad then
      note("This line is not read as a directive: '%s'. It must start with exactly '#SBATCH ' followed by the option.", line)
    end
  end
  """,
  tests=[({"script": "#!/bin/bash\n# SBATCH --time=10\n"}, "OK", None, {"msg": "not read as a directive"}),
         ({"script": "#!/bin/bash\n#SBATCH--mem=4G\n"}, "OK", None, {"msg": "not read as a directive"}),
         ({"script": "#!/bin/bash\n#SBATCH --time=10\n"}, "OK"), ({}, "OK")],
  caveats=["Lines starting with ##SBATCH are a common way to comment a directive out on purpose; they trigger the hint too."])

J("reject-pbs-only-scripts", "Reject scripts that only have #PBS directives", "script-checks",
  """Reject scripts carrying #PBS directives and no #SBATCH ones. Slurm's partial PBS compatibility
  accepts them but drops the options it does not understand, with surprising results.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local pbs, sbatch = false, false
  for line in script_lines(job_desc) do
    if line:match("^#PBS%s") then pbs = true end
    if line:match("^#SBATCH%s") then sbatch = true end
  end
  if pbs and not sbatch then
    return reject("This is a PBS script. Convert the #PBS lines to #SBATCH; see %s", HELP_URL)
  end
  """,
  cfg='HELP_URL = "https://slurm.schedmd.com/rosetta.html"',
  tests=[({"script": "#!/bin/bash\n#PBS -l nodes=2\n./a\n"}, "ERROR"), ({"script": "#!/bin/bash\n#PBS -l x\n#SBATCH -N 2\n./a\n"}, "OK"), ({}, "OK")])

J("inject-script-preamble", "Insert a site preamble into every batch script", "script-checks",
  """Add a line right after the shebang that sources a site profile, so every batch job starts with
  the same module setup and environment regardless of the user's dotfiles.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local script = job_desc.script
  if script:find(PREAMBLE, 1, true) then return slurm.SUCCESS end
  local first, rest = script:match("^(#![^\\n]*\\n)(.*)$")
  if first and (first:find("bash", 1, true) or first:match("/sh%s*$") or first:match("/sh\\n")) then
    job_desc.script = first .. PREAMBLE .. "\\n" .. rest
  end
  """,
  cfg='PREAMBLE = ". /etc/profile.d/site-hpc.sh" -- one shell line added after the shebang',
  tests=[({"script": "#!/bin/bash\n#SBATCH -t 5\nhostname\n"}, "OK", {"script": "#!/bin/bash\n. /etc/profile.d/site-hpc.sh\n#SBATCH -t 5\nhostname\n"}),
         ({"script": "#!/usr/bin/env python3\nprint(1)\n"}, "OK", {"script": "#!/usr/bin/env python3\nprint(1)\n"}), ({}, "OK")],
  caveats=["Changing user scripts surprises people. Announce it, and keep the preamble to one harmless line.",
           "Directives are parsed by sbatch before the plugin runs, so inserting a line above them does no harm."])

J("block-secrets-in-script", "Reject batch scripts that contain credentials", "script-checks",
  """Reject scripts with what look like hard-coded keys or passwords. Batch scripts are stored by the
  controller and in accounting when job script storage is on, where many people can read them.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    for _, pattern in ipairs(SECRET_PATTERNS) do
      if line:match(pattern) then
        return reject("Your script appears to contain a credential (%s...). Read it from a protected file instead.", line:sub(1, 24))
      end
    end
  end
  """,
  cfg="""
  SECRET_PATTERNS = {
    "AWS_SECRET_ACCESS_KEY%s*=%s*%S",
    "AKIA[A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9]",
    "%-%-%-%-%-BEGIN [A-Z ]*PRIVATE KEY",
    "[Pp][Aa][Ss][Ss][Ww][Oo][Rr][Dd]%s*=%s*['\\"]?[^%s'\\"$][^%s'\\"]+",
    "ghp_[A-Za-z0-9]+",
  }
  """,
  tests=[({"script": "#!/bin/bash\nexport AWS_SECRET_ACCESS_KEY=abc123\n"}, "ERROR"), ({"script": "#!/bin/bash\nPASSWORD='hunter2'\n"}, "ERROR"),
         ({"script": "#!/bin/bash\nPASSWORD=$(cat ~/.pw)\n./run\n"}, "OK"), ({}, "OK")],
  caveats=["Pattern matching finds the obvious cases only. Treat it as a seat belt, not as secret scanning."])

J("restrict-shebang-interpreters", "Allow only approved script interpreters", "script-checks",
  """Accept batch scripts only when their shebang names an approved interpreter. Stops scripts
  pointing at interpreters in home directories that do not exist on compute nodes.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local first = job_desc.script:match("^#!%s*([^\\n]*)") or ""
  local prog, arg = first:match("^(%S+)%s*(%S*)")
  if prog == "/usr/bin/env" then prog = arg end
  local base = (prog or ""):match("([^/]+)$") or ""
  base = base:gsub("[%d%.]+$", "")
  if not ALLOWED[base] then
    return reject("Interpreter '%s' is not supported for batch scripts. Use one of: %s.", first, ALLOWED_NAMES)
  end
  """,
  cfg="""
  ALLOWED = { bash = true, sh = true, zsh = true, python = true, perl = true, Rscript = true }
  ALLOWED_NAMES = "bash, sh, zsh, python, perl, Rscript"
  """,
  tests=[({"script": "#!/home/alice/bin/fish\n"}, "ERROR"), ({"script": "#!/usr/bin/env python3.11\n"}, "OK"),
         ({"script": "#!/bin/bash -l\n"}, "OK"), ({}, "OK")])

J("warn-no-launcher-in-multinode-script", "Warn when a multi-node script never calls srun", "script-checks",
  """Flag multi-node batch jobs whose script contains no srun, mpirun or mpiexec. Without a launcher
  the script runs on the first node only and the rest sit idle.""",
  """
  if not is_batch(job_desc) or node_count(job_desc) < 2 then return slurm.SUCCESS end
  local s = job_desc.script
  if not (s:find("srun", 1, true) or s:find("mpirun", 1, true) or s:find("mpiexec", 1, true)) then
    note("This job asks for %d nodes but the script never calls srun or mpirun, so only the first node will do any work.",
         node_count(job_desc))
  end
  """,
  tests=[({"script": "#!/bin/bash\n./a.out\n", "min_nodes": 4}, "OK", None, {"msg": "first node"}),
         ({"script": "#!/bin/bash\nsrun ./a.out\n", "min_nodes": 4}, "OK"), ({"script": "#!/bin/bash\n./a.out\n"}, "OK")])

J("block-placeholder-jobs", "Reject jobs that only sleep to hold resources", "script-checks",
  """Reject batch scripts whose only real command is a long sleep or an endless loop. They are used
  to hold nodes for later ssh access and waste the allocation.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local commands, sleeper = 0, false
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and line:match("%S") then
      commands = commands + 1
      if line:match("^%s*sleep%s+inf") or line:match("^%s*sleep%s+%d%d%d%d%d") or
         line:match("^%s*while%s+true") or line:match("^%s*tail%s+%-f%s+/dev/null") then
        sleeper = true
      end
    end
  end
  if sleeper and commands <= MAX_COMMANDS then
    return reject("Jobs that only wait (sleep, endless loops) are not allowed. Use salloc for interactive access.")
  end
  """,
  cfg="MAX_COMMANDS = 3 -- scripts this short that contain a sleeper are rejected",
  tests=[({"script": "#!/bin/bash\nsleep infinity\n"}, "ERROR"), ({"script": "#!/bin/bash\nhostname\nsleep 999999\n"}, "ERROR"),
         ({"script": "#!/bin/bash\n./a\n./b\n./c\nsleep 100000\n"}, "OK"), ({"script": "#!/bin/bash\nsleep 30\n"}, "OK"), ({}, "OK")])

J("block-crypto-miners", "Reject batch scripts that launch crypto miners", "script-checks",
  """Reject scripts naming well-known mining programs or pool protocols, and log the attempt with
  the user name. A tripwire for compromised accounts as much as for misuse.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local lower = job_desc.script:lower()
  for _, word in ipairs(SIGNATURES) do
    if lower:find(word, 1, true) then
      slurm.log_error("job_submit: possible miner from user %s (uid %d): matched '%s'", tostring(job_desc.user_name), uid, word)
      return reject("This job was rejected by site policy. Contact the HPC team if you think this is a mistake.")
    end
  end
  """,
  cfg='SIGNATURES = { "xmrig", "minerd", "cpuminer", "stratum+tcp://", "ethminer", "nicehash" }',
  tests=[({"script": "#!/bin/bash\n./xmrig -o stratum+tcp://pool:3333\n"}, "ERROR"), ({"script": "#!/bin/bash\n./simulate\n"}, "OK"), ({}, "OK")],
  caveats=["Trivial to evade by renaming the binary. Its value is the log line when someone does not bother."])

J("block-sbatch-wrap", "Block sbatch --wrap submissions", "script-checks",
  """Reject jobs created with sbatch --wrap. Wrapped one-liners leave no script on disk, which makes
  them hard to reproduce and hard to support.""",
  """
  if is_batch(job_desc) and job_desc.script:find("# This script was created by sbatch --wrap.", 1, true) then
    return reject("--wrap is not accepted here. Put your commands in a script file and submit that.")
  end
  """,
  tests=[({"script": "#!/bin/sh\n# This script was created by sbatch --wrap.\n\nhostname\n"}, "ERROR"), ({"script": "#!/bin/sh\nhostname\n"}, "OK"), ({}, "OK")],
  caveats=["Relies on the comment line sbatch writes into wrapped scripts; check it against your Slurm version."])

J("warn-hardcoded-tmp", "Warn about hard-coded /tmp paths in scripts", "script-checks",
  """Point out scripts that write to /tmp directly on clusters where each job gets its own scratch
  directory in TMPDIR. Shared /tmp fills up and takes the node down with it.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and (line:match("[%s=>\\"']/tmp/") or line:match("^/tmp/")) then
      note("Your script uses /tmp directly. Use $TMPDIR, which is private to the job and cleaned up afterwards.")
      break
    end
  end
  """,
  tests=[({"script": "#!/bin/bash\ncp data /tmp/work\n"}, "OK", None, {"msg": "TMPDIR"}), ({"script": "#!/bin/bash\ncp data $TMPDIR/work\n"}, "OK"), ({}, "OK")])

J("warn-self-resubmitting-scripts", "Flag batch scripts that resubmit themselves", "script-checks",
  """Note in the controller log, and remind the user, when a script calls sbatch on itself. Chains
  without a stop condition are the usual source of runaway submission loops.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local s = job_desc.script
  if s:match("sbatch[^\\n]*%$0") or s:match("sbatch[^\\n]*%${?BASH_SOURCE") or s:match("sbatch[^\\n]*%$SLURM_JOB_NAME") then
    note("This script resubmits itself. Make sure it has a stop condition; runaway chains will be cancelled.")
    info("job_submit: self-resubmitting script from user %s", tostring(job_desc.user_name))
  end
  """,
  tests=[({"script": "#!/bin/bash\n./step\nsbatch $0\n"}, "OK", None, {"msg": "stop condition"}), ({"script": "#!/bin/bash\n./step\n"}, "OK"), ({}, "OK")])

J("warn-unlimited-core-dumps", "Warn when scripts enable unlimited core dumps", "script-checks",
  """Tell users whose scripts run 'ulimit -c unlimited' where core files will land and how large
  they can be, before a 500-rank crash fills their quota.""",
  """
  if is_batch(job_desc) and job_desc.script:match("ulimit%s+%-c%s+unlimited") then
    note("Core dumps are enabled in this script. A crash writes one core file per task into %s; check your quota.",
         job_desc.work_dir or "the working directory")
  end
  """,
  tests=[({"script": "#!/bin/bash\nulimit -c unlimited\nsrun ./a\n"}, "OK", None, {"msg": "Core dumps"}), ({"script": "#!/bin/bash\nsrun ./a\n"}, "OK"), ({}, "OK")])

J("suggest-set-e", "Suggest error handling in multi-step scripts", "script-checks",
  """Hint at 'set -e' when a bash script runs several commands with no error handling at all.
  Otherwise a failed first step is followed by hours of computing on missing input.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local s = job_desc.script
  if not s:match("^#![^\\n]*bash") then return slurm.SUCCESS end
  if s:match("set%s+%-[%a]*e") or s:find("||", 1, true) or s:find("$?", 1, true) or s:find("trap ", 1, true) then
    return slurm.SUCCESS
  end
  local commands = 0
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and line:match("%S") then commands = commands + 1 end
  end
  if commands >= MIN_COMMANDS then
    note("Tip: add 'set -e' near the top of your script so it stops at the first failed command.")
  end
  """,
  cfg="MIN_COMMANDS = 4 -- only hint on scripts with at least this many commands",
  tests=[({"script": "#!/bin/bash\n./a\n./b\n./c\n./d\n"}, "OK", None, {"msg": "set -e"}), ({"script": "#!/bin/bash\nset -euo pipefail\n./a\n./b\n./c\n./d\n"}, "OK"),
         ({"script": "#!/bin/bash\n./a\n"}, "OK"), ({}, "OK")])

J("block-login-node-paths", "Reject scripts that use login-node-only paths", "script-checks",
  """Reject scripts that refer to paths existing only on login nodes, such as a local software tree,
  and name the equivalent path that compute nodes can see.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") then
      for prefix, instead in pairs(LOGIN_ONLY) do
        if line:find(prefix, 1, true) then
          return reject("%s exists only on the login nodes. Use %s in batch jobs.", prefix, instead)
        end
      end
    end
  end
  """,
  cfg='LOGIN_ONLY = { ["/opt/login-tools/"] = "/apps/", ["/local/home/"] = "/home/" } -- login-only prefix -> replacement',
  tests=[({"script": "#!/bin/bash\n/opt/login-tools/bin/convert x\n"}, "ERROR"), ({"script": "#!/bin/bash\n/apps/bin/convert x\n"}, "OK"), ({}, "OK")])
