--[[
  site-factor-from-qos-priority.lua
  Copy QOS priority into the site factor

  Set the site factor to a multiple of the job's QOS priority. Handy when
  you want QOS to count twice as much for one class of job without retuning
  PriorityWeightQOS for everyone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/site-factor-from-qos-priority/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MULTIPLIER = 10

local function check(job_desc, part_list, uid, job_rec)
  local qos = job_desc.qos or job_desc.default_qos
  if qos == nil then return slurm.SUCCESS end
  local prio = slurm.get_qos_priority(qos)
  if prio > 0 then job_desc.site_factor = prio * MULTIPLIER end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
