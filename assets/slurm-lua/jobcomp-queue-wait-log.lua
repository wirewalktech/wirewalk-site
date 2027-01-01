--[[
  jobcomp-queue-wait-log.lua
  Log queue wait time per job

  Append queue wait time for every started job, with partition and QOS. The
  raw material for answering whether waits really got worse this month.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-queue-wait-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/queue_wait.csv" -- start_epoch,partition,qos,account,cpus,wait_seconds

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" or (job_rec.start_time or 0) <= 0 then return slurm.SUCCESS end
  append_line(LOG_FILE, string.format("%d,%s,%s,%s,%d,%d", job_rec.start_time, tostring(job_rec.partition), tostring(job_rec.qos),
                                      tostring(job_rec.account), job_rec.total_cpus or 0, job_rec.start_time - (job_rec.submit_time or job_rec.start_time)))
  return slurm.SUCCESS
end

return slurm.SUCCESS
