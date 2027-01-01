--[[
  default-no-requeue.lua
  Make jobs non-requeueable unless asked

  Set --no-requeue on jobs that did not choose, on clusters where
  JobRequeue=1 is configured for the sake of a few workflows. A job that is
  not restart-safe then fails cleanly after a node crash.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-no-requeue/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.requeue == slurm.NO_VAL16 then job_desc.requeue = 0 end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
