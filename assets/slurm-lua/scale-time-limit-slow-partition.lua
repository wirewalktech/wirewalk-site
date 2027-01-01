--[[
  scale-time-limit-slow-partition.lua
  Scale time limits on slower hardware partitions

  Multiply the requested time limit by a factor when the job goes to a
  partition of older, slower nodes, so a script tuned for the fast partition
  does not time out there.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/scale-time-limit-slow-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FACTOR = { long = 1.5 } -- by partition name; 1.5 means 50% more time

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE then return slurm.SUCCESS end
  local factor = FACTOR[job_desc.partition or ""]
  if factor then
    job_desc.time_limit = math.ceil(t * factor)
    note("Time limit scaled by %.2f for partition %s.", factor, job_desc.partition)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
