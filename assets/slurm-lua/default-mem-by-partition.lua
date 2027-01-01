--[[
  default-mem-by-partition.lua
  Set default memory per CPU by partition

  Apply a different default memory per CPU depending on the partition, for
  clusters where node types differ a lot in memory per core.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-mem-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULTS = { batch = 3800, bigmem = 15000, gpu = 7500 } -- MB per CPU, by partition
local FALLBACK_MB = 2000 -- MB per CPU elsewhere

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
  if mem_mb(job_desc) ~= nil or job_desc.mem_per_tres ~= nil then return slurm.SUCCESS end
  local part = job_desc.partition or default_partition(part_list)
  job_desc.min_mem_per_cpu = DEFAULTS[part] or FALLBACK_MB
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
