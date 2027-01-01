--[[
  reject-expired-accounts.lua
  Reject jobs charged to expired accounts

  Refuse submissions against accounts whose end date has passed, from a
  table of dates in the script. The user is told the date and who to contact
  instead of getting a bare accounting error.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-expired-accounts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXPIRES = { trial = "2026-12-31", proj123 = "2027-06-30" } -- account -> last valid day
local CONTACT = "Contact the HPC help desk to renew." -- appended to the message

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account
  local ends = account and EXPIRES[account]
  if ends and os.date("%Y-%m-%d") > ends then
    return reject("Account %s expired on %s. %s", account, ends, CONTACT)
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
