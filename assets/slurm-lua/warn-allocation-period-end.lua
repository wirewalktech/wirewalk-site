--[[
  warn-allocation-period-end.lua
  Remind users before the allocation period ends

  In the last days before usage counters reset, remind each submitter of the
  date so they are not surprised when priorities and remaining hours change
  overnight.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-allocation-period-end/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PERIOD_END = { year = 2027, month = 1, day = 8, hour = 0 }
local WARN_DAYS = 14

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local days_left = math.floor((os.time(PERIOD_END) - os.time()) / 86400)
  if days_left >= 0 and days_left <= WARN_DAYS then
    note("The current allocation period ends in %d day(s). Unused hours do not carry over.", days_left)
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
