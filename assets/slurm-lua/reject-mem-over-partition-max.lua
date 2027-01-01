--[[
  reject-mem-over-partition-max.lua
  Reject memory above the partition MaxMemPerNode

  Check --mem against the MaxMemPerNode of the requested partition and say
  which partition and which limit were hit, instead of leaving the job
  pending.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-mem-over-partition-max/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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

-- Memory request in MB as (amount, per_cpu). Returns nil when no memory
-- was requested.
local function mem_mb(job_desc)
  local per_cpu = job_desc.min_mem_per_cpu
  if per_cpu ~= nil and per_cpu ~= slurm.NO_VAL64 then return per_cpu, true end
  local per_node = job_desc.min_mem_per_node
  if per_node ~= nil and per_node ~= slurm.NO_VAL64 then return per_node, false end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local mem, per_cpu = mem_mb(job_desc)
  if not mem or per_cpu then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local part = name and part_list[name]
  if part == nil then return slurm.SUCCESS end
  local cap = part.max_mem_per_node
  if cap ~= nil and cap ~= slurm.NO_VAL64 and cap > 0 and mem > cap then
    return reject("Partition %s allows at most %d MB per node; you asked for %d MB.", name, cap, mem)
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
