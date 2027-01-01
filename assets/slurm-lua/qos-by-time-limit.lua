--[[
  qos-by-time-limit.lua
  Assign a QOS from the job time limit

  Choose short, normal or long QOS from the time limit when no QOS was
  requested, so shorter jobs get the higher priority their QOS carries
  automatically.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/qos-by-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHORT_MAX = 60 -- minutes; at or below this the job is "short"
local NORMAL_MAX = 1440 -- minutes; above this the job is "long"

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if job_desc.qos ~= nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  if t ~= slurm.INFINITE and t <= SHORT_MAX then job_desc.qos = "short"
  elseif t ~= slurm.INFINITE and t <= NORMAL_MAX then job_desc.qos = "normal"
  else job_desc.qos = "long" end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
