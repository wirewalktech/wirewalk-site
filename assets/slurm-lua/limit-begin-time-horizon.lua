--[[
  limit-begin-time-horizon.lua
  Limit how far ahead --begin can defer a job

  Reject jobs whose --begin time is further in the future than a set number
  of days. Jobs parked for months clutter the queue and usually outlive the
  account they were submitted under.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/limit-begin-time-horizon/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_DAYS = 30 -- furthest allowed start deferral

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local b = job_desc.begin_time
  if b ~= nil and b > 0 and b - os.time() > MAX_DAYS * 86400 then
    return reject("--begin may be at most %d days from now.", MAX_DAYS)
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
