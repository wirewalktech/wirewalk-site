--[[
  validate-account-format.lua
  Validate the format of account names

  Reject account names that do not match the site's naming pattern before
  they reach accounting, with a message showing what a valid name looks
  like.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-account-format/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "^[a-z][a-z0-9%-]+%d*$" -- Lua pattern an account must match
local EXAMPLE = "proj123" -- shown to the user

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account
  if account ~= nil and not account:match(PATTERN) then
    return reject_with(slurm.ESLURM_INVALID_ACCOUNT, "'%s' is not a valid account name. Accounts look like %s.", account, EXAMPLE)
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
