--[[
  default-wckey-from-account.lua
  Default the WCKey to the account name

  Set the WCKey to the account name when none is given, so WCKey-based
  reports have no empty rows while users who need a finer key can still set
  one.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-wckey-from-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.wckey == nil then
    local account = job_desc.account or job_desc.default_account
    if account then job_desc.wckey = account end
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
