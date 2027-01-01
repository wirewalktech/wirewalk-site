NV = "@slurm.NO_VAL"
INF = "@slurm.INFINITE"

J("require-time-limit", "Require a time limit on every Slurm job", "time-limits",
  """Reject jobs submitted without --time. Backfill can only plan around jobs whose walltime it knows,
  so jobs that silently inherit the partition maximum make the whole queue slower.""",
  """
  if job_desc.time_limit == slurm.NO_VAL then
    return reject("No time limit given. Add --time=HH:MM:SS (or D-HH:MM) to your submission.")
  end
  """,
  tests=[({}, "ERROR"), ({"time_limit": 90}, "OK"), ({"time_limit": INF}, "OK")],
  caveats=["Users can still ask for the partition maximum. Pair this with a cap if that is a problem."])

J("cap-time-limit", "Cap Slurm job time limits cluster-wide", "time-limits",
  """Reject any job asking for more walltime than a single cluster-wide maximum, on submit and on
  scontrol update. Use it when partitions have different MaxTime values but policy has one hard ceiling.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  if t == slurm.INFINITE or t > MAX_MINUTES then
    return reject("Time limit is above the site maximum of %s.", fmt_time(MAX_MINUTES))
  end
  """,
  cfg="MAX_MINUTES = 7 * 1440 -- longest allowed time limit, in minutes",
  mod="same",
  tests=[({"time_limit": 10081}, "ERROR"), ({"time_limit": 10080}, "OK"), ({"time_limit": INF}, "ERROR"), ({}, "OK"),
         ({"time_limit": 20000}, "ERROR", None, {"rec": {"job_id": 5, "time_limit": 60}})])

J("clamp-time-limit", "Lower oversized time limits instead of rejecting", "time-limits",
  """Quietly reduce a time limit that is above the site maximum and tell the user what happened.
  Friendlier than a rejection for workflows that hard-code a large --time.""",
  """
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_MINUTES) then
    job_desc.time_limit = MAX_MINUTES
    note("Time limit reduced to the site maximum of %s.", fmt_time(MAX_MINUTES))
  end
  """,
  cfg="MAX_MINUTES = 2 * 1440 -- time limits above this are lowered to it",
  tests=[({"time_limit": 5000}, "OK", {"time_limit": 2880}), ({"time_limit": INF}, "OK", {"time_limit": 2880}),
         ({"time_limit": 100}, "OK", {"time_limit": 100}), ({}, "OK", {"time_limit": "@unset"})])

J("default-time-limit-by-partition", "Set a default time limit per partition", "time-limits",
  """Fill in a short default time limit when the user gave none, using a table keyed by partition.
  Unlike DefaultTime in slurm.conf the default is visible in the plugin and the user is told about it.""",
  """
  if job_desc.time_limit ~= slurm.NO_VAL then return slurm.SUCCESS end
  local part = job_desc.partition or default_partition(part_list)
  local mins = DEFAULTS[part] or FALLBACK
  job_desc.time_limit = mins
  note("No --time given; using %s for partition %s.", fmt_time(mins), part or "(default)")
  """,
  cfg="""
  DEFAULTS = { batch = 60, debug = 10, gpu = 120 } -- minutes, by partition name
  FALLBACK = 30 -- minutes, for partitions not listed
  """,
  tests=[({}, "OK", {"time_limit": 60}), ({"partition": "gpu"}, "OK", {"time_limit": 120}),
         ({"partition": "long"}, "OK", {"time_limit": 30}), ({"time_limit": 5}, "OK", {"time_limit": 5})],
  caveats=["A request naming several partitions (-p a,b) is not in the table and gets the fallback."])

J("reject-unlimited-time", "Reject jobs that ask for unlimited time", "time-limits",
  """Refuse --time=UNLIMITED (and --time=0, which means the same). Partitions with MaxTime=INFINITE
  otherwise accept jobs that never end and can never be backfilled around.""",
  """
  if job_desc.time_limit == slurm.INFINITE then
    return reject("Unlimited time limits are not accepted. Give a real --time value.")
  end
  """,
  mod="same",
  tests=[({"time_limit": INF}, "ERROR"), ({"time_limit": 600}, "OK"), ({}, "OK")])

J("round-time-limit-up", "Round time limits up to a fixed step", "time-limits",
  """Round each time limit up to the next multiple of a step such as 15 minutes. Fewer distinct
  walltimes means fewer distinct backfill reservations for the scheduler to track.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t % STEP == 0 then return slurm.SUCCESS end
  job_desc.time_limit = (math.floor(t / STEP) + 1) * STEP
  """,
  cfg="STEP = 15 -- minutes",
  tests=[({"time_limit": 61}, "OK", {"time_limit": 75}), ({"time_limit": 60}, "OK", {"time_limit": 60}),
         ({"time_limit": 1}, "OK", {"time_limit": 15}), ({"time_limit": INF}, "OK", {"time_limit": INF})],
  caveats=["Rounding up can push a request just over a partition MaxTime. Run a cap after it."])

J("time-limit-vs-partition-max", "Reject time limits above the partition MaxTime", "time-limits",
  """Compare the request with the MaxTime of the partition it names and reject it straight away with
  a clear message. Without this the job is accepted and sits pending forever with reason PartitionTimeLimit.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local names = partitions_of(job_desc)
  if #names == 0 then names = { default_partition(part_list) } end
  local fits = false
  for _, name in ipairs(names) do
    local part = part_list[name]
    if part == nil or part.max_time == nil or part.max_time == slurm.INFINITE or
       (t ~= slurm.INFINITE and t <= part.max_time) then
      fits = true
    end
  end
  if not fits then
    return reject("Time limit is longer than partition %s allows.", table.concat(names, ","))
  end
  """,
  tests=[({"time_limit": 3000}, "ERROR"), ({"time_limit": 2880}, "OK"), ({"partition": "debug", "time_limit": 31}, "ERROR"),
         ({"partition": "debug,long", "time_limit": 5000}, "OK"), ({"partition": "debug", "time_limit": INF}, "ERROR")],
  caveats=["A partition the user cannot see is not in part_list and is treated as fitting."])

J("cap-time-by-partition-table", "Apply per-partition time caps from a table", "time-limits",
  """Enforce time caps that are tighter than the partitions' own MaxTime, from a table in the script.
  Handy for a temporary squeeze before maintenance without touching slurm.conf.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    local cap = CAPS[name]
    if cap and (t == slurm.INFINITE or t > cap) then
      return reject("Partition %s is limited to %s for now.", name, fmt_time(cap))
    end
  end
  """,
  cfg="CAPS = { gpu = 720, long = 4320 } -- minutes, by partition name",
  mod="same",
  tests=[({"partition": "gpu", "time_limit": 721}, "ERROR"), ({"partition": "gpu", "time_limit": 720}, "OK"),
         ({"partition": "batch", "time_limit": 2880}, "OK"), ({"partition": "batch,long", "time_limit": 5000}, "ERROR")])

J("set-time-min-for-backfill", "Set --time-min so backfill can shrink jobs", "time-limits",
  """Give every job a minimum time equal to a fraction of its time limit when the user set none.
  The backfill scheduler may then start the job early with a shorter limit to fill a gap.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t < SMALLEST then return slurm.SUCCESS end
  if job_desc.time_min ~= slurm.NO_VAL then return slurm.SUCCESS end
  job_desc.time_min = math.max(SMALLEST, math.floor(t * FRACTION))
  """,
  cfg="""
  FRACTION = 0.5 -- time_min as a share of the time limit
  SMALLEST = 30 -- minutes; jobs shorter than this are left alone
  """,
  tests=[({"time_limit": 600}, "OK", {"time_min": 300}), ({"time_limit": 40}, "OK", {"time_min": 30}),
         ({"time_limit": 20}, "OK", {"time_min": "@unset"}), ({"time_limit": 600, "time_min": 100}, "OK", {"time_min": 100})],
  caveats=["Only do this if your applications checkpoint. A job started with a shortened limit is killed at that limit."])

J("reject-time-min-above-limit", "Reject --time-min larger than --time", "time-limits",
  """Catch a minimum time that is greater than the time limit. It is almost always a typo and the
  scheduler's own error for it is hard for users to read.""",
  """
  local t, m = job_desc.time_limit, job_desc.time_min
  if t ~= slurm.NO_VAL and m ~= slurm.NO_VAL and t ~= slurm.INFINITE and m > t then
    return reject("--time-min (%d min) is larger than --time (%d min).", m, t)
  end
  """,
  tests=[({"time_limit": 60, "time_min": 120}, "ERROR"), ({"time_limit": 60, "time_min": 60}, "OK"), ({"time_min": 10}, "OK")])

J("cap-node-hours", "Cap node-hours per Slurm job", "time-limits",
  """Limit nodes multiplied by walltime for a single job. Large jobs may run, and long jobs may run,
  but not both at once, which keeps one submission from reserving the machine for days.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  if t == slurm.INFINITE then return reject("Give a real time limit so node-hours can be checked.") end
  local node_hours = node_count(job_desc) * t / 60
  if node_hours > MAX_NODE_HOURS then
    return reject("This job asks for %d node-hours; the limit is %d. Use fewer nodes or less time.",
                  math.floor(node_hours), MAX_NODE_HOURS)
  end
  """,
  cfg="MAX_NODE_HOURS = 2000 -- per job",
  tests=[({"min_nodes": 100, "time_limit": 1440}, "ERROR"), ({"min_nodes": 10, "time_limit": 1440}, "OK"),
         ({"time_limit": 2880}, "OK"), ({"min_nodes": 2, "time_limit": INF}, "ERROR")],
  caveats=["Uses the minimum node count. A job submitted with a range such as -N 2-64 is judged on 2."])

J("cap-core-hours", "Cap core-hours per Slurm job", "time-limits",
  """Limit CPUs multiplied by walltime for one job. Stops a single submission from being able to burn a
  large share of an allocation before anyone notices.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE then return slurm.SUCCESS end
  local core_hours = cpu_count(job_desc) * t / 60
  if core_hours > MAX_CORE_HOURS then
    return reject("This job could use %d core-hours; the per-job limit is %d.",
                  math.floor(core_hours), MAX_CORE_HOURS)
  end
  """,
  cfg="MAX_CORE_HOURS = 50000 -- per job",
  tests=[({"num_tasks": 1024, "time_limit": 2940}, "ERROR"), ({"num_tasks": 1024, "time_limit": 600}, "OK"),
         ({"num_tasks": 64, "cpus_per_task": 16, "time_limit": 2940}, "ERROR"), ({}, "OK")],
  caveats=["Node-based requests (-N 10 with no task count) are counted as one CPU. Combine with a node-hour cap."])

J("warn-long-time-limit", "Warn users about very long time limits", "time-limits",
  """Accept the job but print a reminder when the time limit is longer than a threshold. A cheap nudge
  toward checkpointing before a node failure costs someone a week of compute.""",
  """
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > WARN_MINUTES) then
    note("This job may run longer than %s. Make sure it checkpoints; node failures and maintenance will not wait for it.",
         fmt_time(WARN_MINUTES))
  end
  """,
  cfg="WARN_MINUTES = 3 * 1440 -- warn above this many minutes",
  tests=[({"time_limit": 5000}, "OK", None, {"msg": "checkpoints"}), ({"time_limit": 100}, "OK")])

J("cap-time-by-account", "Cap time limits by charge account", "time-limits",
  """Apply different maximum time limits to different accounts, with a default for everyone else.
  Simpler than one QOS per account when walltime is the only thing that differs.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account
  local cap = CAPS[account] or DEFAULT_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Account %s is limited to %s per job.", account or "(none)", fmt_time(cap))
  end
  """,
  cfg="""
  CAPS = { ["ai-lab"] = 4320, trial = 240 } -- minutes, by account
  DEFAULT_CAP = 1440 -- minutes, for accounts not listed
  """,
  mod="""
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local account = job_desc.account or job_rec.account
  local cap = CAPS[account] or DEFAULT_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Account %s is limited to %s per job.", account or "(none)", fmt_time(cap))
  end
  """,
  tests=[({"account": "trial", "time_limit": 300}, "ERROR"), ({"account": "ai-lab", "time_limit": 4000}, "OK"),
         ({"time_limit": 1441}, "ERROR"), ({"time_limit": 1440}, "OK"),
         ({"time_limit": 300}, "ERROR", None, {"rec": {"job_id": 9, "account": "trial"}})])

J("require-time-for-large-jobs", "Require a time limit only on multi-node jobs", "time-limits",
  """Let small jobs fall back to the partition default but insist on an explicit --time once a job asks
  for more than a set number of nodes. Large jobs are the ones backfill has to plan around.""",
  """
  if job_desc.time_limit == slurm.NO_VAL and node_count(job_desc) > NODES then
    return reject("Jobs using more than %d nodes must set --time.", NODES)
  end
  """,
  cfg="NODES = 4 -- jobs above this node count must give a time limit",
  tests=[({"min_nodes": 8}, "ERROR"), ({"min_nodes": 8, "time_limit": 60}, "OK"), ({"min_nodes": 4}, "OK"), ({}, "OK")])

J("limit-begin-time-horizon", "Limit how far ahead --begin can defer a job", "time-limits",
  """Reject jobs whose --begin time is further in the future than a set number of days. Jobs parked
  for months clutter the queue and usually outlive the account they were submitted under.""",
  """
  local b = job_desc.begin_time
  if b ~= nil and b > 0 and b - os.time() > MAX_DAYS * 86400 then
    return reject("--begin may be at most %d days from now.", MAX_DAYS)
  end
  """,
  cfg="MAX_DAYS = 30 -- furthest allowed start deferral",
  tests=[({"begin_time": 1798819200 + 31 * 86400}, "ERROR"), ({"begin_time": 1798819200 + 86400}, "OK"), ({}, "OK")])

J("scale-time-limit-slow-partition", "Scale time limits on slower hardware partitions", "time-limits",
  """Multiply the requested time limit by a factor when the job goes to a partition of older, slower
  nodes, so a script tuned for the fast partition does not time out there.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE then return slurm.SUCCESS end
  local factor = FACTOR[job_desc.partition or ""]
  if factor then
    job_desc.time_limit = math.ceil(t * factor)
    note("Time limit scaled by %.2f for partition %s.", factor, job_desc.partition)
  end
  """,
  cfg="FACTOR = { long = 1.5 } -- by partition name; 1.5 means 50% more time",
  tests=[({"partition": "long", "time_limit": 100}, "OK", {"time_limit": 150}),
         ({"partition": "batch", "time_limit": 100}, "OK", {"time_limit": 100}), ({"time_limit": 7}, "OK", {"time_limit": 7})],
  caveats=["Run it before any cap script, or the scaled value can exceed the partition MaxTime."])

J("default-time-limit-by-qos", "Set a default time limit from the QOS", "time-limits",
  """Fill in a missing time limit from a table keyed by QOS name. Useful when one partition serves
  several QOS levels with very different typical runtimes.""",
  """
  if job_desc.time_limit ~= slurm.NO_VAL then return slurm.SUCCESS end
  local qos = job_desc.qos or job_desc.default_qos
  local mins = qos and DEFAULTS[qos]
  if mins then job_desc.time_limit = mins end
  """,
  cfg="DEFAULTS = { short = 30, normal = 240, long = 2880 } -- minutes, by QOS name",
  tests=[({"qos": "short"}, "OK", {"time_limit": 30}), ({"qos": "other"}, "OK", {"time_limit": "@unset"}),
         ({"qos": "long", "time_limit": 10}, "OK", {"time_limit": 10})])

J("min-time-limit-floor", "Raise very short time limits to a floor", "time-limits",
  """Bump time limits below a floor up to the floor. One-minute limits are usually a mistake and the
  job dies in the prolog or module load before it does anything.""",
  """
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and t < FLOOR then
    job_desc.time_limit = FLOOR
    note("Time limit raised to the %d minute minimum.", FLOOR)
  end
  """,
  cfg="FLOOR = 5 -- minutes",
  tests=[({"time_limit": 1}, "OK", {"time_limit": 5}), ({"time_limit": 5}, "OK", {"time_limit": 5}), ({}, "OK")])

J("cap-gpu-hours", "Cap GPU-hours per Slurm job", "time-limits",
  """Limit GPUs multiplied by walltime for a single job. Long single-GPU jobs and short multi-GPU jobs
  both pass; week-long eight-GPU jobs do not.""",
  """
  local t = job_desc.time_limit
  local gpus = gpu_count(job_desc)
  if gpus == 0 or t == slurm.NO_VAL then return slurm.SUCCESS end
  if t == slurm.INFINITE then return reject("GPU jobs need a real time limit.") end
  if job_desc.tres_per_node ~= nil then gpus = gpus * node_count(job_desc) end
  local gpu_hours = gpus * t / 60
  if gpu_hours > MAX_GPU_HOURS then
    return reject("This job asks for %d GPU-hours; the per-job limit is %d.", math.floor(gpu_hours), MAX_GPU_HOURS)
  end
  """,
  cfg="MAX_GPU_HOURS = 192 -- per job",
  tests=[({"tres_per_node": "gres/gpu:8", "time_limit": 1500}, "ERROR"), ({"tres_per_node": "gres/gpu:1", "time_limit": 10080}, "OK"),
         ({"tres_per_node": "gres/gpu:2", "min_nodes": 4, "time_limit": 1500}, "ERROR"), ({"time_limit": 99999}, "OK"),
         ({"tres_per_job": "gres/gpu:4", "time_limit": INF}, "ERROR")],
  caveats=["Per-task GPU requests are counted per task unit, not multiplied by the task count."])

# ------------------------------------------------------------------ memory
J("require-memory-request", "Require a memory request on every Slurm job", "memory",
  """Reject jobs that give neither --mem nor --mem-per-cpu (nor --mem-per-gpu). Jobs that inherit
  DefMemPerCPU either get killed for using more or block memory they never touch.""",
  """
  if mem_mb(job_desc) == nil and job_desc.mem_per_tres == nil then
    return reject("No memory request. Add --mem=<size> or --mem-per-cpu=<size>.")
  end
  """,
  tests=[({}, "ERROR"), ({"min_mem_per_cpu": 2000}, "OK"), ({"min_mem_per_node": 16000}, "OK"),
         ({"mem_per_tres": "gres/gpu:8000"}, "OK")])

J("cap-mem-per-cpu", "Cap memory per CPU on Slurm jobs", "memory",
  """Reject --mem-per-cpu values above what a core's share of node memory is. Otherwise Slurm either
  rejects with a vague message or quietly bumps the CPU count, depending on MaxMemPerCPU.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if mem and per_cpu and mem > MAX_MB_PER_CPU then
    return reject("--mem-per-cpu=%dM is above the %dM available per core. Ask for more CPUs or use --mem.",
                  mem, MAX_MB_PER_CPU)
  end
  """,
  cfg="MAX_MB_PER_CPU = 4000 -- node memory divided by cores, in MB",
  mod="same",
  tests=[({"min_mem_per_cpu": 8000}, "ERROR"), ({"min_mem_per_cpu": 4000}, "OK"), ({"min_mem_per_node": 64000}, "OK"), ({}, "OK")])

J("cap-mem-per-node", "Cap memory per node on Slurm jobs", "memory",
  """Reject --mem requests larger than the biggest node can supply. The job would otherwise be accepted
  and pend forever, or be rejected with a message that does not say which number is wrong.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if mem and not per_cpu and mem > MAX_MB_PER_NODE then
    return reject("--mem=%dM is more than any node has (%dM).", mem, MAX_MB_PER_NODE)
  end
  """,
  cfg="MAX_MB_PER_NODE = 1000000 -- largest node RealMemory, in MB",
  mod="same",
  tests=[({"min_mem_per_node": 2000000}, "ERROR"), ({"min_mem_per_node": 512000}, "OK"), ({"min_mem_per_cpu": 2000000}, "OK")])

J("default-mem-per-cpu", "Set a default memory per CPU", "memory",
  """Give jobs with no memory request a per-CPU default and tell the user. The same effect as
  DefMemPerCPU, but the user sees the number at submit time instead of discovering it after an OOM kill.""",
  """
  if mem_mb(job_desc) == nil and job_desc.mem_per_tres == nil then
    job_desc.min_mem_per_cpu = DEFAULT_MB
    note("No memory requested; using %d MB per CPU.", DEFAULT_MB)
  end
  """,
  cfg="DEFAULT_MB = 2000 -- MB per CPU",
  tests=[({}, "OK", {"min_mem_per_cpu": 2000}), ({"min_mem_per_node": 100}, "OK", {"min_mem_per_cpu": "@unset"}),
         ({"mem_per_tres": "gres/gpu:100"}, "OK", {"min_mem_per_cpu": "@unset"})])

J("default-mem-by-partition", "Set default memory per CPU by partition", "memory",
  """Apply a different default memory per CPU depending on the partition, for clusters where node
  types differ a lot in memory per core.""",
  """
  if mem_mb(job_desc) ~= nil or job_desc.mem_per_tres ~= nil then return slurm.SUCCESS end
  local part = job_desc.partition or default_partition(part_list)
  job_desc.min_mem_per_cpu = DEFAULTS[part] or FALLBACK_MB
  """,
  cfg="""
  DEFAULTS = { batch = 3800, bigmem = 15000, gpu = 7500 } -- MB per CPU, by partition
  FALLBACK_MB = 2000 -- MB per CPU elsewhere
  """,
  tests=[({}, "OK", {"min_mem_per_cpu": 3800}), ({"partition": "bigmem"}, "OK", {"min_mem_per_cpu": 15000}),
         ({"partition": "debug"}, "OK", {"min_mem_per_cpu": 2000}), ({"partition": "gpu", "min_mem_per_node": 5}, "OK", {"min_mem_per_node": 5})])

J("convert-mem-per-cpu-to-cpus", "Raise CPUs per task to cover a large --mem-per-cpu", "memory",
  """When memory per CPU is above a core's share, raise cpus-per-task so the job is charged for the
  cores whose memory it takes, and lower memory per CPU to match. The total memory stays the same.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if not (mem and per_cpu) or mem <= MB_PER_CORE then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  local factor = math.ceil(mem / MB_PER_CORE)
  job_desc.cpus_per_task = cpt * factor
  job_desc.min_mem_per_cpu = math.ceil(mem / factor)
  note("Memory per CPU is above %d MB; CPUs per task raised from %d to %d.", MB_PER_CORE, cpt, cpt * factor)
  """,
  cfg="MB_PER_CORE = 4000 -- node memory divided by cores, in MB",
  tests=[({"min_mem_per_cpu": 16000}, "OK", {"cpus_per_task": 4, "min_mem_per_cpu": 4000}),
         ({"min_mem_per_cpu": 10000, "cpus_per_task": 2}, "OK", {"cpus_per_task": 6, "min_mem_per_cpu": 3334}),
         ({"min_mem_per_cpu": 4000}, "OK", {"cpus_per_task": "@unset"})],
  caveats=["Slurm's MaxMemPerCPU does a similar adjustment itself. Use one or the other, not both."])

J("reject-mem-zero", "Reject --mem=0 on shared partitions", "memory",
  """Refuse --mem=0, which asks for all memory on every allocated node. On partitions where nodes are
  shared it turns a one-core job into a whole-node job without saying so.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if mem == 0 and not per_cpu then
    for _, name in ipairs(partitions_of(job_desc)) do
      if WHOLE_NODE_OK[name] then return slurm.SUCCESS end
    end
    return reject("--mem=0 takes all memory on the node. Ask for the memory you need, or use --exclusive.")
  end
  """,
  cfg="WHOLE_NODE_OK = { bigmem = true } -- partitions where --mem=0 is fine",
  tests=[({"min_mem_per_node": 0}, "ERROR"), ({"min_mem_per_node": 0, "partition": "bigmem"}, "OK"),
         ({"min_mem_per_node": 1}, "OK"), ({}, "OK")])

J("min-memory-floor", "Raise tiny memory requests to a floor", "memory",
  """Lift memory requests below a floor up to the floor. Requests of a few megabytes are usually a
  missing unit suffix and end in an immediate out-of-memory kill.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if mem and mem > 0 and mem < FLOOR_MB then
    if per_cpu then job_desc.min_mem_per_cpu = FLOOR_MB else job_desc.min_mem_per_node = FLOOR_MB end
    note("Memory request raised from %d MB to the %d MB minimum. Did you forget a G suffix?", mem, FLOOR_MB)
  end
  """,
  cfg="FLOOR_MB = 256 -- smallest useful request, in MB",
  tests=[({"min_mem_per_node": 16}, "OK", {"min_mem_per_node": 256}), ({"min_mem_per_cpu": 4}, "OK", {"min_mem_per_cpu": 256}),
         ({"min_mem_per_node": 0}, "OK", {"min_mem_per_node": 0}), ({"min_mem_per_node": 1024}, "OK", {"min_mem_per_node": 1024})])

J("cap-total-job-memory", "Cap total memory across all nodes of a job", "memory",
  """Limit memory per node multiplied by node count. Catches a user copying --mem=500G onto a 40-node
  job, which would tie up every large-memory node on the cluster.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if not mem then return slurm.SUCCESS end
  local total
  if per_cpu then total = mem * cpu_count(job_desc) else total = mem * node_count(job_desc) end
  if total > MAX_TOTAL_MB then
    return reject("This job asks for %d GB of memory in total; the per-job limit is %d GB.",
                  math.floor(total / 1024), math.floor(MAX_TOTAL_MB / 1024))
  end
  """,
  cfg="MAX_TOTAL_MB = 4 * 1024 * 1024 -- 4 TB per job, in MB",
  tests=[({"min_mem_per_node": 512000, "min_nodes": 40}, "ERROR"), ({"min_mem_per_node": 512000, "min_nodes": 2}, "OK"),
         ({"min_mem_per_cpu": 8000, "num_tasks": 1024}, "ERROR"), ({}, "OK")])

J("warn-mem-near-node-size", "Warn when --mem is close to a whole node", "memory",
  """Tell the user when a per-node memory request is within a few percent of total node memory.
  Such a job can only start on a completely empty node and will wait much longer than expected.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if mem and not per_cpu and mem >= NODE_MB * THRESHOLD and mem <= NODE_MB then
    note("--mem=%dM is nearly a whole node (%dM). The job will wait for an empty node; ask for less if you can.",
         mem, NODE_MB)
  end
  """,
  cfg="""
  NODE_MB = 256000 -- RealMemory of a standard node, in MB
  THRESHOLD = 0.9 -- warn at this share of node memory
  """,
  tests=[({"min_mem_per_node": 250000}, "OK", None, {"msg": "nearly a whole node"}), ({"min_mem_per_node": 64000}, "OK")])

J("cap-memory-by-account", "Cap per-node memory by charge account", "memory",
  """Apply a lower memory ceiling to selected accounts, such as trial or teaching accounts, while
  leaving research accounts at the hardware limit.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if not mem then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  local cap = CAPS[account]
  if not cap then return slurm.SUCCESS end
  local per_node = mem
  if per_cpu then per_node = mem * cpu_count(job_desc) / node_count(job_desc) end
  if per_node > cap then
    return reject("Account %s is limited to %d MB of memory per node.", account, cap)
  end
  """,
  cfg="CAPS = { trial = 16000, teaching = 32000 } -- MB per node, by account",
  tests=[({"account": "trial", "min_mem_per_node": 32000}, "ERROR"), ({"account": "trial", "min_mem_per_node": 8000}, "OK"),
         ({"account": "trial", "min_mem_per_cpu": 4000, "num_tasks": 8}, "ERROR"), ({"min_mem_per_node": 500000}, "OK")])

J("reject-mem-over-partition-max", "Reject memory above the partition MaxMemPerNode", "memory",
  """Check --mem against the MaxMemPerNode of the requested partition and say which partition and
  which limit were hit, instead of leaving the job pending.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if not mem or per_cpu then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local part = name and part_list[name]
  if part == nil then return slurm.SUCCESS end
  local cap = part.max_mem_per_node
  if cap ~= nil and cap ~= slurm.NO_VAL64 and cap > 0 and mem > cap then
    return reject("Partition %s allows at most %d MB per node; you asked for %d MB.", name, cap, mem)
  end
  """,
  tests=[({"min_mem_per_node": 300000}, "ERROR"), ({"min_mem_per_node": 256000}, "OK"),
         ({"partition": "bigmem", "min_mem_per_node": 300000}, "OK"), ({"partition": "debug", "min_mem_per_node": 9999999}, "OK")],
  caveats=["Only single-partition requests are checked. Partitions without MaxMemPerNode are not limited."])

J("require-mem-on-shared-partitions", "Require --mem only on shared partitions", "memory",
  """Insist on a memory request for partitions where nodes are shared, and skip the check on
  whole-node partitions where memory is implied by the node.""",
  """
  if mem_mb(job_desc) ~= nil or job_desc.mem_per_tres ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and SHARED[name] then
    return reject("Partition %s shares nodes between jobs. Add --mem or --mem-per-cpu.", name)
  end
  """,
  cfg="SHARED = { batch = true, gpu = true, debug = true } -- partitions that share nodes",
  tests=[({}, "ERROR"), ({"partition": "long"}, "OK"), ({"partition": "gpu", "min_mem_per_cpu": 1000}, "OK")])

J("round-memory-to-gb", "Round memory requests up to whole gigabytes", "memory",
  """Round per-node memory requests up to the next gigabyte. Odd megabyte values fragment node memory
  and leave slivers no other job can use.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if mem and not per_cpu and mem > 0 and mem % 1024 ~= 0 then
    job_desc.min_mem_per_node = (math.floor(mem / 1024) + 1) * 1024
  end
  """,
  tests=[({"min_mem_per_node": 1500}, "OK", {"min_mem_per_node": 2048}), ({"min_mem_per_node": 4096}, "OK", {"min_mem_per_node": 4096}),
         ({"min_mem_per_cpu": 1500}, "OK", {"min_mem_per_cpu": 1500})])

J("cap-tmp-disk-request", "Cap --tmp local disk requests", "memory",
  """Reject --tmp values larger than the local scratch any node has. The job is otherwise accepted
  and can never be scheduled.""",
  """
  local tmp = job_desc.pn_min_tmp_disk
  if tmp ~= slurm.NO_VAL and tmp > MAX_TMP_MB then
    return reject("--tmp=%dM is more local disk than any node has (%dM).", tmp, MAX_TMP_MB)
  end
  """,
  cfg="MAX_TMP_MB = 900000 -- largest TmpDisk value in slurm.conf, in MB",
  tests=[({"pn_min_tmp_disk": 2000000}, "ERROR"), ({"pn_min_tmp_disk": 100000}, "OK"), ({}, "OK")])

J("default-tmp-disk", "Set a default --tmp local disk request", "memory",
  """Give every job a small default --tmp so the scheduler avoids nodes whose local disk is nearly
  full or missing. Jobs that set their own value are left alone.""",
  """
  if job_desc.pn_min_tmp_disk == slurm.NO_VAL then
    job_desc.pn_min_tmp_disk = DEFAULT_TMP_MB
  end
  """,
  cfg="DEFAULT_TMP_MB = 1024 -- MB of local scratch every job should be able to count on",
  tests=[({}, "OK", {"pn_min_tmp_disk": 1024}), ({"pn_min_tmp_disk": 50000}, "OK", {"pn_min_tmp_disk": 50000})],
  caveats=["Needs an accurate TmpDisk on every node definition, or nodes will be skipped for no reason."])

J("reject-mem-per-cpu-on-gpu-partition", "Require --mem-per-gpu or --mem on GPU partitions", "memory",
  """On GPU partitions, refuse --mem-per-cpu and ask for --mem or --mem-per-gpu. Memory sized by CPU
  count rarely matches what a GPU job needs and makes GPU nodes hard to pack.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if mem and per_cpu then
    for _, name in ipairs(partitions_of(job_desc)) do
      if GPU_PARTITIONS[name] then
        return reject("On partition %s use --mem or --mem-per-gpu, not --mem-per-cpu.", name)
      end
    end
  end
  """,
  cfg="GPU_PARTITIONS = { gpu = true } -- partitions this rule applies to",
  tests=[({"partition": "gpu", "min_mem_per_cpu": 4000}, "ERROR"), ({"partition": "gpu", "min_mem_per_node": 4000}, "OK"),
         ({"partition": "batch", "min_mem_per_cpu": 4000}, "OK")])

J("cap-memory-per-task", "Cap memory per task", "memory",
  """Limit memory per task (memory per CPU times CPUs per task). Useful on clusters that sell
  fixed-size task slots, where one fat task would take several slots' worth of memory.""",
  """
  local mem, per_cpu = mem_mb(job_desc)
  if not (mem and per_cpu) then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if mem * cpt > MAX_MB_PER_TASK then
    return reject("%d MB per task is above the %d MB limit.", mem * cpt, MAX_MB_PER_TASK)
  end
  """,
  cfg="MAX_MB_PER_TASK = 64000 -- MB",
  tests=[({"min_mem_per_cpu": 8000, "cpus_per_task": 16}, "ERROR"), ({"min_mem_per_cpu": 8000, "cpus_per_task": 8}, "OK"),
         ({"min_mem_per_cpu": 70000}, "ERROR"), ({"min_mem_per_node": 999999}, "OK")])
