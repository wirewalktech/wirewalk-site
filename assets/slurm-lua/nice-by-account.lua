--[[
  nice-by-account.lua
  Apply a nice value by charge account

  Add a fixed nice value to jobs from listed accounts, for example accounts
  that have used up their allocation but are still allowed to run at the
  back of the queue.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NICE = { overdrawn = 5000, trial = 200 } -- account -> nice

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account or ""
  local nice = NICE[account]
  if nice and job_desc.nice == slurm.NO_VAL then
    job_desc.nice = slurm.NICE_OFFSET + nice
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
