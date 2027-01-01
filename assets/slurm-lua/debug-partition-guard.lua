--[[
  debug-partition-guard.lua
  Keep the debug partition for small test jobs

  Reject arrays, large task counts and held-open jobs in the debug partition
  so it stays free for the quick tests it exists for.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/debug-partition-guard/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEBUG = "debug" -- partition name
local MAX_CPUS = 32 -- largest job accepted there

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

-- True when the request names the given partition (alone or in a list).
local function in_partition(job_desc, wanted)
  if job_desc.partition == nil then return false end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    if name == wanted then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if not in_partition(job_desc, DEBUG) then return slurm.SUCCESS end
  if job_desc.array_inx ~= nil then
    return reject("Job arrays are not allowed in partition %s.", DEBUG)
  end
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("Partition %s is limited to %d CPUs per job.", DEBUG, MAX_CPUS)
  end
  if job_desc.dependency ~= nil then
    return reject("Jobs with dependencies are not allowed in partition %s.", DEBUG)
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
