--[[
  restrict-account-to-hours.lua
  Limit an account to set hours of the day

  Accept jobs from selected accounts only during a daily window, such as a
  teaching account that should run during lab sessions and not compete with
  research overnight.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-account-to-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HOURS = { teaching = { 9, 17 } } -- account -> { first hour, hour it closes }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local window = HOURS[job_desc.account or job_desc.default_account or ""]
  if window == nil then return slurm.SUCCESS end
  local hour = tonumber(os.date("%H"))
  if hour < window[1] or hour >= window[2] then
    return reject("Account %s can submit between %d:00 and %d:00.", job_desc.account or job_desc.default_account, window[1], window[2])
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
