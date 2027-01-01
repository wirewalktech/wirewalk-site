--[[
  block-interactive-from-compute-nodes.lua
  Block nested allocations from compute nodes

  Reject interactive allocations requested from a compute node. Nested
  salloc sessions started inside another job are a common cause of orphaned
  allocations.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-interactive-from-compute-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local COMPUTE_PATTERN = "^node%d+" -- Lua pattern matching compute node hostnames

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  local host = job_desc.alloc_node
  if not is_batch(job_desc) and host ~= nil and host:match(COMPUTE_PATTERN) then
    return reject("Start interactive sessions from a login node, not from inside another job (%s).", host)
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
