--[[
  warn-huge-environment.lua
  Warn about very large submission environments

  Flag batch jobs submitted with an unusually large environment. The whole
  environment is stored with the job, and megabyte-sized ones slow the
  controller and hit message size limits.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-huge-environment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MODULES = 40
local MAX_PATH_LENGTH = 8000

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.environment == nil then return slurm.SUCCESS end
  local script = job_desc.script or ""
  local count = 0
  for _ in script:gmatch("\n") do count = count + 1 end
  local env = job_desc.environment
  local modules = env.LOADEDMODULES or ""
  local loaded = 0
  for _ in modules:gmatch("[^:]+") do loaded = loaded + 1 end
  if loaded > MAX_MODULES or #(env.PATH or "") > MAX_PATH_LENGTH then
    note("Your environment is very large (%d modules loaded, PATH %d characters). Consider 'module purge' and loading what you need in the script.",
         loaded, #(env.PATH or ""))
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
