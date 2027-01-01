--[[
  normalize-account-case.lua
  Lowercase account names in submissions

  Convert -A values to lower case. Accounts are stored lower case in the
  database, and mixed-case input from users is a steady source of
  invalid-account tickets.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/normalize-account-case/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account ~= nil and job_desc.account ~= job_desc.account:lower() then
    job_desc.account = job_desc.account:lower()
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
