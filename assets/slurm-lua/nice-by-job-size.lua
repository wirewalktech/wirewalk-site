--[[
  nice-by-job-size.lua
  Scale nice value with job size

  Add a nice value proportional to the CPUs a job requests, nudging small
  jobs ahead. A blunt tool for sites that do not run the multifactor
  job-size factor.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-by-job-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CPUS_PER_POINT = 16 -- one nice point per this many CPUs
local MAX_NICE = 1000

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.nice ~= slurm.NO_VAL then return slurm.SUCCESS end
  local nice = math.min(MAX_NICE, math.floor(cpu_count(job_desc) / CPUS_PER_POINT))
  if nice > 0 then job_desc.nice = slurm.NICE_OFFSET + nice end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
