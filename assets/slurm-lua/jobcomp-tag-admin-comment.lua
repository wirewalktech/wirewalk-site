--[[
  jobcomp-tag-admin-comment.lua
  Add wait and run time to the admin comment

  Write queue wait and run time into each finished job's admin comment,
  where it is stored with the accounting record and shows up in sacct
  without any extra tooling.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-tag-admin-comment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Run time in seconds, 0 for jobs that never started.
local function elapsed_of(job_rec)
  local start, finish = job_rec.start_time or 0, job_rec.end_time or 0
  if start <= 0 or finish < start then return 0 end
  return finish - start
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local wait = 0
  if (job_rec.start_time or 0) > 0 then wait = job_rec.start_time - (job_rec.submit_time or job_rec.start_time) end
  local tag = string.format("wait_s=%d run_s=%d", wait, elapsed_of(job_rec))
  if job_rec.admin_comment ~= nil and job_rec.admin_comment ~= "" then tag = job_rec.admin_comment .. " " .. tag end
  job_rec.admin_comment = tag
  return slurm.SUCCESS
end

return slurm.SUCCESS
