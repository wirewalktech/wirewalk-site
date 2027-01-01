--[[
  default-qos-by-partition.lua
  Set the default QOS from the partition

  Assign a QOS based on the partition when the user gave none, so
  per-partition limits can live in QOS definitions without users having to
  type two options.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-qos-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_PARTITION = { debug = "debug", gpu = "gpu", long = "long" } -- partition -> QOS

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and BY_PARTITION[name] then job_desc.qos = BY_PARTITION[name] end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
