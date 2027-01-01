--[[
  jobcomp-walltime-accuracy.lua
  Log how much of the time limit each job used

  Log jobs that used only a small fraction of their requested walltime.
  Over-requested limits are the main thing that makes backfill scheduling
  worse than it needs to be.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-walltime-accuracy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/overrequested_time.log"
local LOW_FRACTION = 0.1 -- log jobs that used less than this share of the limit
local MIN_LIMIT_MINUTES = 120 -- ignore short requests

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

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" or state_name(job_rec.job_state) ~= "COMPLETED" then return slurm.SUCCESS end
  local limit = job_rec.time_limit or 0
  if limit <= 0 or limit >= slurm.NO_VAL or limit < MIN_LIMIT_MINUTES then return slurm.SUCCESS end
  local used = elapsed_of(job_rec) / (limit * 60)
  if used < LOW_FRACTION then
    append_line(LOG_FILE, string.format("%s user=%s job=%d requested_min=%d used_pct=%d", os.date("%Y-%m-%d", job_rec.end_time),
                                        tostring(job_rec.user_name), job_rec.job_id, limit, math.floor(used * 100)))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
