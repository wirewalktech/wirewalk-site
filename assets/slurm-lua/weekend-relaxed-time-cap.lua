--[[
  weekend-relaxed-time-cap.lua
  Allow longer jobs at weekends

  Apply a normal time cap on weekdays and a longer one for jobs submitted
  from Friday evening to Sunday, when the machine is quieter and long runs
  disturb fewer people.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/weekend-relaxed-time-cap/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WEEKDAY_CAP = 1440 -- minutes
local WEEKEND_CAP = 3600
local FRIDAY_FROM_HOUR = 18

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local weekend = clock.wday == 7 or clock.wday == 1 or (clock.wday == 6 and clock.hour >= FRIDAY_FROM_HOUR)
  local cap = weekend and WEEKEND_CAP or WEEKDAY_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Time limit is capped at %s %s.", fmt_time(cap), weekend and "this weekend" or "on weekdays (longer at weekends)")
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
