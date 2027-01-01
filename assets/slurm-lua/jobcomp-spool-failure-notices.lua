--[[
  jobcomp-spool-failure-notices.lua
  Spool failed-job notices for an external mailer

  Drop a small file per failed job into a spool directory for a separate
  service to turn into a ticket, chat message or email. Notification work
  stays out of the controller.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-spool-failure-notices/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SPOOL = "/var/spool/slurm/notices"
local NOTIFY = { FAILED = true, TIMEOUT = true, OUT_OF_MEMORY = true, NODE_FAIL = true }

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local state = state_name(job_rec.job_state)
  if not NOTIFY[state] then return slurm.SUCCESS end
  local fh = io.open(string.format("%s/%d.notice", SPOOL, job_rec.job_id), "w")
  if fh == nil then
    slurm.log_error("jobcomp: cannot write to %s", SPOOL)
    return slurm.SUCCESS
  end
  fh:write(string.format("job_id=%d\nuser=%s\nstate=%s\nname=%s\nwork_dir=%s\nstdout=%s\n", job_rec.job_id, tostring(job_rec.user_name),
                         state, tostring(job_rec.name), tostring(job_rec.work_dir), tostring(job_rec.std_out)))
  fh:close()
  return slurm.SUCCESS
end

return slurm.SUCCESS
