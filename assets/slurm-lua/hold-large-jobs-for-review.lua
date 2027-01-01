--[[
  hold-large-jobs-for-review.lua
  Hold very large jobs for administrator review

  Accept jobs above a size threshold but submit them held, and tell the
  user. An administrator looks at the request and releases it with scontrol
  release.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/hold-large-jobs-for-review/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local REVIEW_NODES = 64
local REVIEW_CPUS = 4096

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Line in the slurmctld log.
local function info(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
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

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

-- Submit the job held (priority 0) so an administrator has to release it.
local function hold(job_desc)
  job_desc.priority = 0
end

local function check(job_desc, part_list, uid, job_rec)
  if node_count(job_desc) >= REVIEW_NODES or cpu_count(job_desc) >= REVIEW_CPUS then
    hold(job_desc)
    note("Jobs this large are reviewed before they run. Your job is held; the HPC team will release it or contact you.")
    info("job_submit: held large job from uid %d for review", uid)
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
