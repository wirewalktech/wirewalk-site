--[[
  inject-site-environment.lua
  Add site variables to every batch job

  Add a fixed set of site variables, such as the cluster name and scratch
  root, to the environment of every batch job so portable scripts can rely
  on them.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/inject-site-environment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SITE_VARS = { SITE_CLUSTER = "hpc1", SITE_SCRATCH = "/scratch", SITE_HELP = "hpc-help@example.org" }

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env == nil then return slurm.SUCCESS end
  for name, value in pairs(SITE_VARS) do
    if env[name] == nil then env[name] = value end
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
