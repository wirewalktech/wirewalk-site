--[[
  dependency-same-user-only.lua
  Allow dependencies only on your own jobs

  Reject a dependency on another user's job. It is rarely intended and lets
  one user's cancelled job strand someone else's work.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/dependency-same-user-only/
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
  if dep == nil or uid == 0 then return slurm.SUCCESS end
  for id in dep:gmatch(":(%d+)") do
    local other = slurm.jobs[id]
    if other ~= nil and other.user_id ~= job_desc.user_id then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Job %s belongs to another user; you can only depend on your own jobs.", id)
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
