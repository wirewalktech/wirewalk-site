--[[
  jobcomp-csv.lua
  Write finished jobs to a CSV file

  Append a CSV row per finished job, with a header when the file is new.
  Opens directly in a spreadsheet for sites that want usage numbers without
  running slurmdbd.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-csv/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CSV_FILE = "/var/log/slurm/jobs.csv"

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

-- GPUs in a formatted TRES string such as "cpu=8,mem=64G,node=1,gres/gpu=2".
local function gpus_allocated(tres)
  return tonumber((tres or ""):match("gres/gpu=(%d+)")) or 0
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local fh = io.open(CSV_FILE, "r")
  if fh == nil then
    append_line(CSV_FILE, "job_id,user,account,partition,state,submit,start,end,elapsed_s,cpus,nodes,gpus")
  else
    fh:close()
  end
  append_line(CSV_FILE, string.format("%d,%s,%s,%s,%s,%d,%d,%d,%d,%d,%d,%d", job_rec.job_id, tostring(job_rec.user_name),
                                      tostring(job_rec.account), tostring(job_rec.partition), state_name(job_rec.job_state),
                                      job_rec.submit_time or 0, job_rec.start_time or 0, job_rec.end_time or 0, elapsed_of(job_rec),
                                      job_rec.total_cpus or 0, job_rec.total_nodes or 0, gpus_allocated(job_rec.tres_fmt_alloc_str)))
  return slurm.SUCCESS
end

return slurm.SUCCESS
