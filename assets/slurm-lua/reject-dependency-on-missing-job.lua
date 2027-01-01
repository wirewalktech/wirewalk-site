--[[
  reject-dependency-on-missing-job.lua
  Reject dependencies on jobs that do not exist

  Look each dependency job id up in the controller's job table and reject
  ids it has never heard of, which are usually typos or jobs that were
  purged long ago.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-dependency-on-missing-job/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for id in dep:gmatch(":(%d+)") do
    if slurm.jobs[id] == nil then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Job %s in --dependency is not in the queue (finished long ago, or a typo).", id)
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
