--[[
  reject-fewer-tasks-than-nodes.lua
  Reject jobs with fewer tasks than nodes

  Catch -N larger than -n. At least one node would have nothing to run,
  which is nearly always a mix-up between nodes and tasks.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-fewer-tasks-than-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tasks, nodes = job_desc.num_tasks, job_desc.min_nodes
  if tasks ~= slurm.NO_VAL and nodes ~= slurm.NO_VAL and tasks > 0 and tasks < nodes then
    return reject("%d nodes requested for only %d tasks. Check -N and -n.", nodes, tasks)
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
