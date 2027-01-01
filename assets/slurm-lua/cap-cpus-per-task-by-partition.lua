--[[
  cap-cpus-per-task-by-partition.lua
  Cap CPUs per task by partition

  Apply a per-partition ceiling on --cpus-per-task from a table, for
  clusters whose partitions have different core counts per node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-cpus-per-task-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CORES = { batch = 64, gpu = 32, bigmem = 96 } -- cores per node, by partition

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local cap = name and CORES[name]
  if cap and cpt > cap then
    return reject("Nodes in partition %s have %d cores; --cpus-per-task=%d cannot fit.", name, cap, cpt)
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
