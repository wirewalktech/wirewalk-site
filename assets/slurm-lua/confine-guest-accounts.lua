--[[
  confine-guest-accounts.lua
  Confine guest users to one partition

  Force jobs from guest or workshop logins, recognized by user name pattern,
  into a single partition with small limits regardless of what they request.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/confine-guest-accounts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GUEST_PATTERN = "^guest%d+$"
local GUEST_PARTITION = "debug"
local MAX_MINUTES = 30

local function check(job_desc, part_list, uid, job_rec)
  local user = job_desc.user_name or ""
  if not user:match(GUEST_PATTERN) then return slurm.SUCCESS end
  job_desc.partition = GUEST_PARTITION
  if job_desc.time_limit == slurm.NO_VAL or job_desc.time_limit > MAX_MINUTES then
    job_desc.time_limit = MAX_MINUTES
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
