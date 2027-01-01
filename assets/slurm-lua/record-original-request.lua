--[[
  record-original-request.lua
  Keep the original request in the admin comment

  Save the time limit, partition and QOS the user actually asked for in the
  admin comment before other rules rewrite them. Place it first in a chain
  of scripts.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/record-original-request/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  local requested = string.format("req:time=%s,part=%s,qos=%s",
                                  (t == slurm.NO_VAL) and "-" or (t == slurm.INFINITE and "inf" or string.format("%d", t)),
                                  job_desc.partition or "-", job_desc.qos or "-")
  job_desc.admin_comment = requested
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
