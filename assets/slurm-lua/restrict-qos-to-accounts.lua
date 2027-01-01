--[[
  restrict-qos-to-accounts.lua
  Restrict a QOS to listed accounts

  Allow selected QOS names only for particular accounts from a table in the
  script, as a quick override on top of what the accounting database grants.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-qos-to-accounts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local RESTRICTED = { urgent = { physics = true } } -- QOS -> accounts allowed

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local allowed = job_desc.qos and RESTRICTED[job_desc.qos]
  if allowed == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not allowed[account] then
    return reject_with(slurm.ESLURM_INVALID_QOS, "QOS %s is not available to account %s.", job_desc.qos, account)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
