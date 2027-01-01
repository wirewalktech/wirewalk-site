--[[
  jobcomp-short-job-detector.lua
  Detect floods of very short jobs

  Count jobs per user that ran for less than a minute and log a warning at
  each multiple of a threshold. Thousands of few-second jobs cost more in
  scheduling than in compute.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-short-job-detector/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHORT_SECONDS = 60
local WARN_EVERY = 500

-- Run time in seconds, 0 for jobs that never started.
local function elapsed_of(job_rec)
  local start, finish = job_rec.start_time or 0, job_rec.end_time or 0
  if start <= 0 or finish < start then return 0 end
  return finish - start
end

local short = {} -- user -> count

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" or (job_rec.start_time or 0) <= 0 then return slurm.SUCCESS end
  if elapsed_of(job_rec) >= SHORT_SECONDS then return slurm.SUCCESS end
  local user = tostring(job_rec.user_name)
  short[user] = (short[user] or 0) + 1
  if short[user] % WARN_EVERY == 0 then
    slurm.log_info("jobcomp: user %s has run %d jobs shorter than %d s since the script was loaded; suggest batching them", user, short[user], SHORT_SECONDS)
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
