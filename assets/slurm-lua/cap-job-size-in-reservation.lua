--[[
  cap-job-size-in-reservation.lua
  Cap job size inside shared reservations

  Limit CPUs and time for jobs in reservations shared by a group, such as a
  workshop, so every participant gets a turn.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-job-size-in-reservation/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NAME_PATTERN = "^course"
local MAX_CPUS = 8
local MAX_MINUTES = 30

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
  local name = job_desc.reservation
  if name == nil or not name:match(NAME_PATTERN) then return slurm.SUCCESS end
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("Jobs in reservation %s are limited to %d CPUs.", name, MAX_CPUS)
  end
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_MINUTES) then
    return reject("Jobs in reservation %s are limited to %d minutes.", name, MAX_MINUTES)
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
