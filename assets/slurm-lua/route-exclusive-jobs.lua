--[[
  route-exclusive-jobs.lua
  Route --exclusive jobs to the whole-node partition

  Move jobs that ask for --exclusive and name no partition to the partition
  that allocates whole nodes, instead of letting them empty out shared
  nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-exclusive-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WHOLE_NODE_PARTITION = "long"

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition == nil and job_desc.shared == slurm.JOB_SHARED_NONE then
    job_desc.partition = WHOLE_NODE_PARTITION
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
