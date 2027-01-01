--[[
  jobcomp-gpu-hours-ledger.lua
  Keep a GPU-hours ledger by account

  Append GPU-hours for each finished GPU job to a ledger file, keyed by
  account and user. A simple feed for chargeback when full accounting
  reports are more than you need.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-gpu-hours-ledger/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LEDGER = "/var/log/slurm/gpu_hours.csv" -- date,account,user,job,gpus,gpu_hours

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
  local gpus = gpus_allocated(job_rec.tres_fmt_alloc_str)
  if gpus == 0 or elapsed_of(job_rec) == 0 then return slurm.SUCCESS end
  append_line(LEDGER, string.format("%s,%s,%s,%d,%d,%.3f", os.date("%Y-%m-%d", job_rec.end_time), tostring(job_rec.account),
                                    tostring(job_rec.user_name), job_rec.job_id, gpus, gpus * elapsed_of(job_rec) / 3600))
  return slurm.SUCCESS
end

return slurm.SUCCESS
