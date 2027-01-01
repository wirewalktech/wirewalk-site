--[[
  set-time-min-for-backfill.lua
  Set --time-min so backfill can shrink jobs

  Give every job a minimum time equal to a fraction of its time limit when
  the user set none. The backfill scheduler may then start the job early
  with a shorter limit to fill a gap.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/set-time-min-for-backfill/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FRACTION = 0.5 -- time_min as a share of the time limit
local SMALLEST = 30 -- minutes; jobs shorter than this are left alone

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t < SMALLEST then return slurm.SUCCESS end
  if job_desc.time_min ~= slurm.NO_VAL then return slurm.SUCCESS end
  job_desc.time_min = math.max(SMALLEST, math.floor(t * FRACTION))
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
