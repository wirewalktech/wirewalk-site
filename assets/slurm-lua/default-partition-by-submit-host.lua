--[[
  default-partition-by-submit-host.lua
  Choose the default partition from the submit host

  Pick the default partition from the login node the job was submitted on,
  for sites with separate login nodes per cluster section or architecture.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-partition-by-submit-host/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_HOST_PREFIX = { ["gpu-login"] = "gpu", ["arm-login"] = "long" } -- hostname prefix -> partition

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil or job_desc.alloc_node == nil then return slurm.SUCCESS end
  for prefix, target in pairs(BY_HOST_PREFIX) do
    if job_desc.alloc_node:sub(1, #prefix) == prefix then
      job_desc.partition = target
      return slurm.SUCCESS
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
