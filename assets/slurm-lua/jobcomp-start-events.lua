--[[
  jobcomp-start-events.lua
  Log job start events

  Log a line when each job starts, using the optional job start event.
  Useful for live dashboards that need to know what just began, not only
  what ended.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-start-events/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/job_events.log"

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event == "job start" then
    append_line(LOG_FILE, string.format("%s START job=%d user=%s partition=%s nodes=%s cpus=%d", os.date("%Y-%m-%dT%H:%M:%S", job_rec.start_time),
                                        job_rec.job_id, tostring(job_rec.user_name), tostring(job_rec.partition), tostring(job_rec.nodes), job_rec.total_cpus or 0))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
