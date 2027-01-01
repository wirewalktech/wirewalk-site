--[[
  exclusive-for-wide-jobs.lua
  Make wide jobs exclusive automatically

  Set --exclusive on jobs at or above a node count. Large MPI runs suffer
  from noisy neighbors, and sharing their nodes saves almost nothing.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/exclusive-for-wide-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WIDE_NODES = 8

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if node_count(job_desc) >= WIDE_NODES and job_desc.shared == slurm.NO_VAL16 then
    job_desc.shared = slurm.JOB_SHARED_NONE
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
