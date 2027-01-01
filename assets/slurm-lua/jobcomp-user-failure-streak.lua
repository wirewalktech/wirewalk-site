--[[
  jobcomp-user-failure-streak.lua
  Warn about users with a streak of failed jobs

  Track consecutive failures per user in memory and log once when a streak
  reaches a threshold. Ten failures in a row usually means a broken script
  being resubmitted in a loop.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-user-failure-streak/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local STREAK = 10

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
end

local streak = {} -- user -> consecutive failures

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local user, state = tostring(job_rec.user_name), state_name(job_rec.job_state)
  if state == "COMPLETED" then
    streak[user] = 0
  elseif state == "FAILED" or state == "OUT_OF_MEMORY" or state == "TIMEOUT" then
    streak[user] = (streak[user] or 0) + 1
    if streak[user] == STREAK then
      slurm.log_info("jobcomp: %d jobs in a row have failed for user %s (latest job %d, state %s)", STREAK, user, job_rec.job_id, state)
    end
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
