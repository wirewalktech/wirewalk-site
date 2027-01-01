--[[
  block-system-uids.lua
  Block jobs from system accounts

  Reject jobs from low-numbered system uids such as daemons and service
  accounts. A compromised service account should not be able to reach the
  compute nodes through the scheduler.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-system-uids/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_UID = 1000 -- first uid of real users
local ALLOWED = { [450] = true } -- service uids that do run jobs (e.g. a CI account)

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local id = job_desc.user_id
  if id ~= 0 and id < MIN_UID and not ALLOWED[id] then
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "System accounts cannot submit jobs.")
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
