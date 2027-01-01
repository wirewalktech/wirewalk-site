--[[
  cap-time-by-account.lua
  Cap time limits by charge account

  Apply different maximum time limits to different accounts, with a default
  for everyone else. Simpler than one QOS per account when walltime is the
  only thing that differs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-time-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { ["ai-lab"] = 4320, trial = 240 } -- minutes, by account
local DEFAULT_CAP = 1440 -- minutes, for accounts not listed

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
  local account = job_desc.account or job_desc.default_account
  local cap = CAPS[account] or DEFAULT_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Account %s is limited to %s per job.", account or "(none)", fmt_time(cap))
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local account = job_desc.account or job_rec.account
  local cap = CAPS[account] or DEFAULT_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Account %s is limited to %s per job.", account or "(none)", fmt_time(cap))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
