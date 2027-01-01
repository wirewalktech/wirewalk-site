--[[
  require-fixed-node-count.lua
  Reject node ranges such as -N 2-8

  Refuse jobs whose minimum and maximum node counts differ. Applications
  that size their MPI layout from the script break when Slurm picks a
  different count each time.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-fixed-node-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local lo, hi = job_desc.min_nodes, job_desc.max_nodes
  if lo ~= slurm.NO_VAL and hi ~= slurm.NO_VAL and hi ~= 0 and lo ~= hi then
    return reject("Node ranges (-N %d-%d) are not accepted here. Ask for one node count.", lo, hi)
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
