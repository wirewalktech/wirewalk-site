--[[
  jobcomp-text-log.lua
  Write a one-line text record per finished job

  Append a readable one-line record for each finished job to a local file:
  id, user, account, partition, state, elapsed time, CPUs and node list. A
  scriptable replacement for jobcomp/filetxt.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-text-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/jobcomp.log"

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
  if event ~= "job finish" then return slurm.SUCCESS end
  append_line(LOG_FILE, string.format("%s JobId=%d User=%s Account=%s Partition=%s State=%s Elapsed=%d CPUs=%d Nodes=%s Name=%s",
                                      os.date("%Y-%m-%dT%H:%M:%S", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                      tostring(job_rec.account), tostring(job_rec.partition), state_name(job_rec.job_state),
                                      elapsed_of(job_rec), job_rec.total_cpus or 0, tostring(job_rec.nodes), tostring(job_rec.name)))
  return slurm.SUCCESS
end

return slurm.SUCCESS
