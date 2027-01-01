--[[
  jobcomp-requeue-counter.lua
  Flag jobs that keep getting requeued

  Log a warning when a job finishes a run with a high restart count. A job
  on its tenth requeue is usually crashing a node each time or being
  preempted in a loop.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-requeue-counter/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_RESTARTS = 5

function slurm_jobcomp_log_record(job_rec, event)
  if event == "job finish" and (job_rec.restart_cnt or 0) >= MAX_RESTARTS then
    slurm.log_info("jobcomp: job %d (user %s) has restarted %d times; last nodes %s", job_rec.job_id,
                   tostring(job_rec.user_name), job_rec.restart_cnt, tostring(job_rec.nodes))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
