--[[
  default-account-by-gid.lua
  Set the account from the primary group id

  Fill in the account from a table of group ids when none was given, for
  sites whose accounts mirror Unix groups but whose users have no default
  association set.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-account-by-gid/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_GID = { [2001] = "physics", [2002] = "ai-lab" } -- primary gid -> account

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account == nil and BY_GID[job_desc.group_id] then
    job_desc.account = BY_GID[job_desc.group_id]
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
