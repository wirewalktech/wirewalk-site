--[[
  restrict-scrontab-jobs.lua
  Keep scrontab jobs small and short

  Apply size and time limits to jobs created by scrontab. Recurring jobs are
  meant for light housekeeping, and a large one repeats its cost every time
  it fires.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-scrontab-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CPUS = 4
local MAX_MINUTES = 60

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

local function check(job_desc, part_list, uid, job_rec)
  if not job_desc.cron_job then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("scrontab jobs are limited to %d CPUs.", MAX_CPUS)
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_MINUTES then
    return reject("scrontab jobs must set a time limit of %d minutes or less (#SCRON -t).", MAX_MINUTES)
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
