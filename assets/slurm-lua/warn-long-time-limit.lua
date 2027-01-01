--[[
  warn-long-time-limit.lua
  Warn users about very long time limits

  Accept the job but print a reminder when the time limit is longer than a
  threshold. A cheap nudge toward checkpointing before a node failure costs
  someone a week of compute.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-long-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WARN_MINUTES = 3 * 1440 -- warn above this many minutes

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > WARN_MINUTES) then
    note("This job may run longer than %s. Make sure it checkpoints; node failures and maintenance will not wait for it.",
         fmt_time(WARN_MINUTES))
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
