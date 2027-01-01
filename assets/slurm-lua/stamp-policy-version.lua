--[[
  stamp-policy-version.lua
  Stamp the policy version on every job

  Append the version of your job_submit policy to each job's admin comment.
  When a rule changes, accounting shows exactly which jobs were admitted
  under which version.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/stamp-policy-version/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local POLICY_VERSION = "2027.01" -- bump whenever the rules change

local function check(job_desc, part_list, uid, job_rec)
  local tag = "policy=" .. POLICY_VERSION
  if job_desc.admin_comment == nil then job_desc.admin_comment = tag
  elseif not job_desc.admin_comment:find(tag, 1, true) then job_desc.admin_comment = job_desc.admin_comment .. " " .. tag end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
