--[[
  clamp-time-to-shutdown.lua
  Shorten jobs to finish before a planned shutdown

  Reduce time limits so jobs end before a planned shutdown time set in the
  script, and tell the user. Jobs that cannot get a useful amount of time
  are rejected instead.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/clamp-time-to-shutdown/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHUTDOWN = { year = 2027, month = 1, day = 2, hour = 6, min = 0 } -- controller local time
local MIN_USEFUL_MINUTES = 30

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local remaining = math.floor((os.time(SHUTDOWN) - os.time()) / 60)
  local t = job_desc.time_limit
  if remaining <= 0 or remaining > 60 * 24 * 60 then return slurm.SUCCESS end
  if remaining < MIN_USEFUL_MINUTES then
    return reject("The cluster shuts down at %s. Please submit after it returns.", os.date("%Y-%m-%d %H:%M", os.time(SHUTDOWN)))
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > remaining then
    job_desc.time_limit = remaining
    note("The cluster shuts down at %s; time limit set to %d minutes so the job can run before then.",
         os.date("%Y-%m-%d %H:%M", os.time(SHUTDOWN)), remaining)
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
