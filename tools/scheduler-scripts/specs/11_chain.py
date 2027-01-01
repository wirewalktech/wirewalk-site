cat("framework", "Running several rules together", "Loader and skeleton scripts for combining single-purpose rules into one job_submit.lua.")

J("job-submit-chain", "Run several job_submit.lua rule files in order", "framework",
  """Slurm loads exactly one job_submit.lua. This loader runs a list of single-purpose rule files one
  after another and stops at the first that rejects the job, so each rule in this library can stay
  in its own file.""",
  """
  local rules, loaded_at = {}, 0

  local function load_rule(name)
    local path = RULE_DIR .. "/" .. name
    local env = setmetatable({}, { __index = _G })
    local chunk, err
    if setfenv then                       -- Lua 5.1
      chunk, err = loadfile(path)
      if chunk then setfenv(chunk, env) end
    else                                  -- Lua 5.2 and later
      chunk, err = loadfile(path, "t", env)
    end
    if not chunk then
      slurm.log_error("job_submit chain: cannot load %s: %s", path, tostring(err))
      return nil
    end
    local ok, run_err = pcall(chunk)
    if not ok then
      slurm.log_error("job_submit chain: %s failed while loading: %s", path, tostring(run_err))
      return nil
    end
    return { name = name, submit = env.slurm_job_submit, modify = env.slurm_job_modify }
  end

  -- Rule files are re-read every RELOAD_SECONDS, so edits go live without a restart.
  local function current_rules()
    local now = os.time()
    if loaded_at ~= 0 and now - loaded_at < RELOAD_SECONDS then return rules, true end
    local fresh, complete = {}, true
    for _, name in ipairs(RULES) do
      local rule = load_rule(name)
      if rule then fresh[#fresh + 1] = rule else complete = false end
    end
    rules, loaded_at = fresh, now
    return rules, complete
  end

  local function run_all(which, ...)
    local list, complete = current_rules()
    if not complete and FAIL_CLOSED then
      slurm.log_user("Job submission is temporarily unavailable (policy files failed to load). Please tell the HPC team.")
      return slurm.ERROR
    end
    for _, rule in ipairs(list) do
      local fn = rule[which]
      if fn then
        local ok, rc = pcall(fn, ...)
        if not ok then
          slurm.log_error("job_submit chain: rule %s raised an error: %s", rule.name, tostring(rc))
          if FAIL_CLOSED then return slurm.ERROR end
        elseif rc ~= slurm.SUCCESS then
          return rc
        end
      end
    end
    return slurm.SUCCESS
  end

  function slurm_job_submit(job_desc, part_list, submit_uid)
    return run_all("submit", job_desc, part_list, submit_uid)
  end

  function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
    return run_all("modify", job_desc, job_rec, part_list, modify_uid)
  end
  """,
  cfg="""
  RULE_DIR = "/etc/slurm/job_submit.d" -- local directory on the controller
  RULES = {                            -- run in this order; the first rejection wins
    "10-require-time-limit.lua",
    "20-clamp-time-limit.lua",
    "30-default-mem-per-cpu.lua",
  }
  RELOAD_SECONDS = 60 -- how often rule files are re-read
  FAIL_CLOSED = false -- true: reject all jobs if any rule file cannot be loaded or crashes
  """,
  raw=True,
  tests=[({"time_limit": 5000}, "OK", {"time_limit": 2880, "min_mem_per_cpu": 2000},
          {"files": {"/etc/slurm/job_submit.d/10-require-time-limit.lua": src_of("require-time-limit"),
                     "/etc/slurm/job_submit.d/20-clamp-time-limit.lua": src_of("clamp-time-limit"),
                     "/etc/slurm/job_submit.d/30-default-mem-per-cpu.lua": src_of("default-mem-per-cpu")}}),
         ({}, "ERROR", {"min_mem_per_cpu": "@unset"},
          {"msg": "No time limit given",
           "files": {"/etc/slurm/job_submit.d/10-require-time-limit.lua": src_of("require-time-limit"),
                     "/etc/slurm/job_submit.d/20-clamp-time-limit.lua": src_of("clamp-time-limit"),
                     "/etc/slurm/job_submit.d/30-default-mem-per-cpu.lua": src_of("default-mem-per-cpu")}}),
         ({"time_limit": 10}, "OK", {"min_mem_per_cpu": 2000},
          {"files": {"/etc/slurm/job_submit.d/30-default-mem-per-cpu.lua": src_of("default-mem-per-cpu"),
                     "/etc/slurm/job_submit.d/20-clamp-time-limit.lua": "this is not lua ("}}),
         ({"time_limit": 10}, "OK", {"min_mem_per_cpu": "@unset"})],
  caveats=["Order matters: put rules that fill in defaults before rules that check limits.",
           "Every rule runs for every submission. A few dozen small rules cost microseconds; rules that read files or scan slurm.jobs cost more.",
           "With FAIL_CLOSED = false a rule file with a syntax error is skipped and logged, and the remaining rules still run."])

J("job-submit-skeleton", "A commented job_submit.lua starting template", "framework",
  """A minimal job_submit.lua with both required functions, the usual helper for rejecting with a
  message, and comments on the things that trip people up: unset values, modify semantics and logging.""",
  """
  -- Numeric fields the user did not set are not nil. They hold one of Slurm's
  -- markers: slurm.NO_VAL (32-bit fields such as time_limit and min_nodes),
  -- slurm.NO_VAL16 (16-bit fields such as cpus_per_task) or slurm.NO_VAL64.
  -- String fields that are not set are nil.
  local function is_set(value)
    return value ~= nil and value ~= slurm.NO_VAL and value ~= slurm.NO_VAL16 and value ~= slurm.NO_VAL64
  end

  -- Called for sbatch, salloc and srun allocation requests, inside slurmctld.
  -- Return slurm.SUCCESS to accept, slurm.ERROR or a slurm.ESLURM_* code to reject.
  function slurm_job_submit(job_desc, part_list, submit_uid)
    if EXAMPLE_RULE and not is_set(job_desc.time_limit) then
      return reject("Please set --time.")
    end
    -- Log with format strings; the log functions call string.format for you.
    slurm.log_debug("job_submit: uid=%d partition=%s", submit_uid, tostring(job_desc.partition))
    return slurm.SUCCESS
  end

  -- Called for scontrol update and similar changes. job_desc holds only the
  -- fields being changed; job_rec is the job as it currently is (read-only).
  function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
    return slurm.SUCCESS
  end
  """,
  cfg="EXAMPLE_RULE = true -- set to false to accept everything",
  raw=True,
  tests=[({}, "ERROR", None, {"msg": "Please set --time."}), ({"time_limit": 10}, "OK"), ({"time_limit": "@slurm.INFINITE"}, "OK")])
