--[[
  jobcomp-oom-log.lua
  Keep a list of out-of-memory jobs

  Append every job that ended in OUT_OF_MEMORY to a file with its memory
  allocation, so repeat offenders and under-sized defaults stand out.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-oom-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/oom_jobs.log"

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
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
  if event == "job finish" and state_name(job_rec.job_state) == "OUT_OF_MEMORY" then
    append_line(LOG_FILE, string.format("%s job=%d user=%s account=%s mem=%s partition=%s",
                                        os.date("%Y-%m-%d %H:%M", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                        tostring(job_rec.account), (job_rec.tres_fmt_alloc_str or ""):match("mem=([^,]+)") or "?", tostring(job_rec.partition)))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
