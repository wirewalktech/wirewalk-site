--[[
  validate-wckey-format.lua
  Validate the format of WCKeys

  Check --wckey against a naming pattern so free-text values do not pollute
  the accounting database with hundreds of one-off keys.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-wckey-format/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "^wp%d+$" -- Lua pattern
local EXAMPLE = "wp12"

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local key = job_desc.wckey
  if key ~= nil and not key:match(PATTERN) then
    return reject_with(slurm.ESLURM_INVALID_WCKEY, "WCKey '%s' is not valid. Expected something like %s.", key, EXAMPLE)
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
