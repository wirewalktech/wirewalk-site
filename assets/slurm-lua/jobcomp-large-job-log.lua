--[[
  jobcomp-large-job-log.lua
  Log the completion of large jobs

  Write a log line whenever a job above a node or GPU threshold finishes,
  with its state and run time. Operators see how the big runs ended without
  querying accounting.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-large-job-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BIG_NODES = 32
local BIG_GPUS = 8

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
end

-- Run time in seconds, 0 for jobs that never started.
local function elapsed_of(job_rec)
  local start, finish = job_rec.start_time or 0, job_rec.end_time or 0
  if start <= 0 or finish < start then return 0 end
  return finish - start
end

-- GPUs in a formatted TRES string such as "cpu=8,mem=64G,node=1,gres/gpu=2".
local function gpus_allocated(tres)
  return tonumber((tres or ""):match("gres/gpu=(%d+)")) or 0
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local gpus = gpus_allocated(job_rec.tres_fmt_alloc_str)
  if (job_rec.total_nodes or 0) >= BIG_NODES or gpus >= BIG_GPUS then
    slurm.log_info("jobcomp: large job %d user=%s nodes=%d gpus=%d state=%s elapsed_min=%d", job_rec.job_id, tostring(job_rec.user_name),
                   job_rec.total_nodes or 0, gpus, state_name(job_rec.job_state), math.floor(elapsed_of(job_rec) / 60))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
