--[[
  cap-queued-jobs-per-user.lua
  Cap pending and running jobs per user

  Reject a submission when the user already has more than a set number of
  jobs in the queue, counted from the controller's job table. A plugin-side
  stand-in for MaxSubmitJobs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-queued-jobs-per-user/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_JOBS = 1000

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local mine = 0
  for _, job in pairs(slurm.jobs) do
    if job.user_id == job_desc.user_id then mine = mine + 1 end
  end
  if mine >= MAX_JOBS and uid ~= 0 then
    return reject("You already have %d jobs in the queue; the limit is %d.", mine, MAX_JOBS)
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
