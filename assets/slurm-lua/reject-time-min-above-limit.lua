--[[
  reject-time-min-above-limit.lua
  Reject --time-min larger than --time

  Catch a minimum time that is greater than the time limit. It is almost
  always a typo and the scheduler's own error for it is hard for users to
  read.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-time-min-above-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local t, m = job_desc.time_limit, job_desc.time_min
  if t ~= slurm.NO_VAL and m ~= slurm.NO_VAL and t ~= slurm.INFINITE and m > t then
    return reject("--time-min (%d min) is larger than --time (%d min).", m, t)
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
