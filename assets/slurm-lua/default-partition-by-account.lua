--[[
  default-partition-by-account.lua
  Choose the default partition from the account

  When no partition is named, pick one from the charge account. Useful where
  each department owns a partition and users should land on their own
  hardware by default.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-partition-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_ACCOUNT = { ["ai-lab"] = "gpu", genomics = "bigmem" } -- account -> partition

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account
  local target = account and BY_ACCOUNT[account]
  if target then job_desc.partition = target end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
