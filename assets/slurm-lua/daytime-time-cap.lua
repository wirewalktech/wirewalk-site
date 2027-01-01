--[[
  daytime-time-cap.lua
  Apply a shorter time cap during working hours

  Cap time limits more tightly for jobs submitted during weekday working
  hours in selected partitions, so daytime turnaround stays quick. Evening
  and weekend submissions are not affected.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/daytime-time-cap/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PARTITION = "debug"
local DAY_START = 8
local DAY_END = 18
local DAY_CAP_MINUTES = 15

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- True when the request names the given partition (alone or in a list).
local function in_partition(job_desc, wanted)
  if job_desc.partition == nil then return false end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    if name == wanted then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or not in_partition(job_desc, PARTITION) then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local working = clock.wday >= 2 and clock.wday <= 6 and clock.hour >= DAY_START and clock.hour < DAY_END
  if working and (t == slurm.INFINITE or t > DAY_CAP_MINUTES) then
    return reject("Between %d:00 and %d:00 on weekdays, jobs in %s are limited to %d minutes.", DAY_START, DAY_END, PARTITION, DAY_CAP_MINUTES)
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
