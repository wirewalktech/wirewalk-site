--[[
  defer-partition-to-night.lua
  Defer jobs in a night partition until evening

  Set a start time of this evening on jobs submitted to the night partition
  during the day, so cheap off-peak work waits for the off-peak window
  without a separate reservation.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/defer-partition-to-night/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NIGHT_PARTITION = "long"
local DAY_START = 7 -- hour of day, controller local time
local NIGHT_START = 20

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  if not in_partition(job_desc, NIGHT_PARTITION) then return slurm.SUCCESS end
  local now = os.time()
  local clock = os.date("*t", now)
  if clock.hour >= DAY_START and clock.hour < NIGHT_START and (job_desc.begin_time == nil or job_desc.begin_time == 0) then
    clock.hour, clock.min, clock.sec = NIGHT_START, 0, 0
    job_desc.begin_time = os.time(clock)
    note("Jobs in partition %s start after %d:00. Yours is scheduled for tonight.", NIGHT_PARTITION, NIGHT_START)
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
