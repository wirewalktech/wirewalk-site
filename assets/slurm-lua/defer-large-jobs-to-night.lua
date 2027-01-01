--[[
  defer-large-jobs-to-night.lua
  Start large jobs only outside working hours

  Defer jobs above a CPU threshold to the evening when they are submitted
  during the working day, keeping daytime capacity for short interactive and
  test work.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/defer-large-jobs-to-night/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LARGE_CPUS = 512
local DAY_START = 8
local DAY_END = 18

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  if cpu_count(job_desc) < LARGE_CPUS then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local weekday = clock.wday >= 2 and clock.wday <= 6
  if weekday and clock.hour >= DAY_START and clock.hour < DAY_END and (job_desc.begin_time == nil or job_desc.begin_time == 0) then
    clock.hour, clock.min, clock.sec = DAY_END, 0, 0
    job_desc.begin_time = os.time(clock)
    note("Jobs of %d CPUs or more start after %d:00 on weekdays.", LARGE_CPUS, DAY_END)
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
