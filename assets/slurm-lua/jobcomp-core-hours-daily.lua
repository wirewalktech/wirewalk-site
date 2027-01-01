--[[
  jobcomp-core-hours-daily.lua
  Write core-hours per account to daily files

  Append core-hours for each finished job to a file named for the day, one
  line per job. Daily files are easy to sum, rotate and hand to a finance
  team.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-core-hours-daily/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DIRECTORY = "/var/log/slurm/usage"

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
  if event ~= "job finish" or elapsed_of(job_rec) == 0 then return slurm.SUCCESS end
  local path = string.format("%s/core-hours-%s.csv", DIRECTORY, os.date("%Y-%m-%d", job_rec.end_time))
  append_line(path, string.format("%s,%s,%d,%.2f", tostring(job_rec.account), tostring(job_rec.user_name), job_rec.job_id,
                                  (job_rec.total_cpus or 0) * elapsed_of(job_rec) / 3600))
  return slurm.SUCCESS
end

return slurm.SUCCESS
