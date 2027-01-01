--[[
  default-apptainer-cache-dir.lua
  Point the Apptainer cache at scratch

  Set APPTAINER_CACHEDIR for batch jobs that do not define it, so container
  layers are cached on scratch instead of filling the user's home quota.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-apptainer-cache-dir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CACHE_ROOT = "/scratch"

local function check(job_desc, part_list, uid, job_rec)
  local env, user = job_desc.environment, job_desc.user_name
  if env == nil or user == nil or env.APPTAINER_CACHEDIR ~= nil then return slurm.SUCCESS end
  env.APPTAINER_CACHEDIR = CACHE_ROOT .. "/" .. user .. "/.apptainer"
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
