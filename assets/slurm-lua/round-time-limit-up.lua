--[[
  round-time-limit-up.lua
  Round time limits up to a fixed step

  Round each time limit up to the next multiple of a step such as 15
  minutes. Fewer distinct walltimes means fewer distinct backfill
  reservations for the scheduler to track.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/round-time-limit-up/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local STEP = 15 -- minutes

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t % STEP == 0 then return slurm.SUCCESS end
  job_desc.time_limit = (math.floor(t / STEP) + 1) * STEP
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
