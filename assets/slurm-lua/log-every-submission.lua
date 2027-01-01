--[[
  log-every-submission.lua
  Log one line per job submission

  Write a compact line to the slurmctld log for every submission: user,
  account, partition, size and time limit. Enough to answer who submitted
  what and when without accounting.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-every-submission/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  local limit = "unset"
  if t == slurm.INFINITE then limit = "unlimited" elseif t ~= slurm.NO_VAL then limit = string.format("%d", t) end
  slurm.log_info("job_submit: user=%s uid=%d account=%s partition=%s qos=%s cpus=%d nodes=%d time=%s name=%s host=%s batch=%s",
                 tostring(job_desc.user_name), uid, tostring(job_desc.account), tostring(job_desc.partition), tostring(job_desc.qos),
                 cpu_count(job_desc), node_count(job_desc), limit, tostring(job_desc.name), tostring(job_desc.alloc_node),
                 tostring(job_desc.script ~= nil))
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
