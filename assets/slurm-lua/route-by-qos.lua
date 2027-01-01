--[[
  route-by-qos.lua
  Choose the partition from the requested QOS

  Set the partition from the QOS when only a QOS was given. Lets users think
  in service levels (debug, normal, long) while partitions stay an
  implementation detail.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-by-qos/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_QOS = { debug = "debug", long = "long" } -- QOS -> partition

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition == nil and job_desc.qos ~= nil and BY_QOS[job_desc.qos] then
    job_desc.partition = BY_QOS[job_desc.qos]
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
