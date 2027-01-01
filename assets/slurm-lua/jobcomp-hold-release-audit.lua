--[[
  jobcomp-hold-release-audit.lua
  Audit job hold and release events

  Record every hold and release with the job's owner and the state reason,
  giving an audit trail of who is holding what and why.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-hold-release-audit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/hold_audit.log"

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event == "job hold" or event == "job release" then
    append_line(LOG_FILE, string.format("%s %s job=%d user=%s reason=%s priority=%d", os.date("%Y-%m-%dT%H:%M:%S"), event:upper():gsub(" ", "_"),
                                        job_rec.job_id, tostring(job_rec.user_name), tostring(job_rec.state_reason), job_rec.priority or 0))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
