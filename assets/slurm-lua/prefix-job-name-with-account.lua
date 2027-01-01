--[[
  prefix-job-name-with-account.lua
  Prefix job names with the account

  Prepend the charge account to each job name unless it is already there, so
  a plain squeue listing shows at a glance whose project each job belongs
  to.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prefix-job-name-with-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SEPARATOR = ":"

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account
  local name = job_desc.name
  if account == nil or name == nil then return slurm.SUCCESS end
  if name:sub(1, #account + 1) ~= account .. SEPARATOR then
    job_desc.name = account .. SEPARATOR .. name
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
