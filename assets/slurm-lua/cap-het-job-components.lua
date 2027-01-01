--[[
  cap-het-job-components.lua
  Limit the number of heterogeneous job components

  Allow heterogeneous jobs but cap how many components one may have. Each
  component is a job record of its own, and very wide het jobs are slow to
  schedule.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-het-job-components/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_COMPONENTS = 4

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local offset = job_desc.het_job_offset
  if offset ~= nil and offset ~= slurm.NO_VAL and offset >= MAX_COMPONENTS then
    return reject("Heterogeneous jobs may have at most %d components.", MAX_COMPONENTS)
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
