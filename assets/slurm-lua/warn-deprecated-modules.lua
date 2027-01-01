--[[
  warn-deprecated-modules.lua
  Warn when deprecated modules are loaded at submit

  Check the modules loaded in the submitting shell against a list of
  deprecated ones and tell the user what to move to, before the old module
  is removed.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-deprecated-modules/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEPRECATED = { ["openmpi/3.1"] = "openmpi/5.0", ["gcc/8.5"] = "gcc/13.2" } -- old -> replacement

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  local loaded = env and env.LOADEDMODULES
  if loaded == nil then return slurm.SUCCESS end
  for module in loaded:gmatch("[^:]+") do
    local replacement = DEPRECATED[module]
    if replacement then
      note("Module %s is deprecated and will be removed. Switch to %s.", module, replacement)
    end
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
