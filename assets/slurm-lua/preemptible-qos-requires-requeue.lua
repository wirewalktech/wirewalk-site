--[[
  preemptible-qos-requires-requeue.lua
  Make jobs in the preemptible QOS requeueable

  Turn on requeue for jobs in the preemptible QOS that did not choose.
  Preempted jobs then go back in the queue instead of being cancelled and
  lost.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/preemptible-qos-requires-requeue/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCAVENGER_QOS = "scavenger"

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos == SCAVENGER_QOS and job_desc.requeue == slurm.NO_VAL16 then
    job_desc.requeue = 1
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
