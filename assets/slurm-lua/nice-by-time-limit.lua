--[[
  nice-by-time-limit.lua
  Scale nice value with requested walltime

  Add nice points in proportion to the hours requested, so that among
  otherwise equal jobs the shorter ones go first.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-by-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NICE_PER_HOUR = 2
local MAX_HOURS = 168 -- stop counting after a week

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if job_desc.nice ~= slurm.NO_VAL or t == slurm.NO_VAL then return slurm.SUCCESS end
  local hours = MAX_HOURS
  if t ~= slurm.INFINITE then hours = math.min(MAX_HOURS, math.floor(t / 60)) end
  if hours > 0 then job_desc.nice = slurm.NICE_OFFSET + hours * NICE_PER_HOUR end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
