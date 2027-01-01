--[[
  job-submit-chain.lua
  Run several job_submit.lua rule files in order

  Slurm loads exactly one job_submit.lua. This loader runs a list of
  single-purpose rule files one after another and stops at the first that
  rejects the job, so each rule in this library can stay in its own file.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/job-submit-chain/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local RULE_DIR = "/etc/slurm/job_submit.d" -- local directory on the controller
local RULES = {                            -- run in this order; the first rejection wins
  "10-require-time-limit.lua",
  "20-clamp-time-limit.lua",
  "30-default-mem-per-cpu.lua",
}
local RELOAD_SECONDS = 60 -- how often rule files are re-read
local FAIL_CLOSED = false -- true: reject all jobs if any rule file cannot be loaded or crashes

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

return slurm.SUCCESS
