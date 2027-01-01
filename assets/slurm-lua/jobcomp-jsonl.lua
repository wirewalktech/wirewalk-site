--[[
  jobcomp-jsonl.lua
  Write finished jobs as JSON lines

  Append one JSON object per finished job to a local file for a log shipper
  such as Filebeat or Vector to pick up. No database or broker connection
  from inside the controller.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-jsonl/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/jobcomp.jsonl"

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

-- Minimal JSON string encoder for log lines.
local function jstr(value)
  if value == nil then return "null" end
  local s = tostring(value):gsub('[%c"\\]', function(c)
    if c == '"' then return '\\"' elseif c == "\\" then return "\\\\" else return " " end
  end)
  return '"' .. s .. '"'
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
  append_line(LOG_FILE, string.format(
    '{"job_id":%d,"user":%s,"account":%s,"partition":%s,"qos":%s,"state":%s,"submit":%d,"start":%d,"end":%d,"elapsed":%d,"cpus":%d,"nodes":%d,"exit_code":%d,"tres":%s}',
    job_rec.job_id, jstr(job_rec.user_name), jstr(job_rec.account), jstr(job_rec.partition), jstr(job_rec.qos),
    jstr(state_name(job_rec.job_state)), job_rec.submit_time or 0, job_rec.start_time or 0, job_rec.end_time or 0,
    elapsed_of(job_rec), job_rec.total_cpus or 0, job_rec.total_nodes or 0, math.floor((job_rec.exit_code or 0) / 256),
    jstr(job_rec.tres_fmt_alloc_str)))
  return slurm.SUCCESS
end

return slurm.SUCCESS
