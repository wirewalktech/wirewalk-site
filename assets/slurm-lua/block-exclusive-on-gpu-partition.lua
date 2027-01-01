--[[
  block-exclusive-on-gpu-partition.lua
  Reject --exclusive on shared GPU partitions

  Refuse --exclusive in GPU partitions. A one-GPU job with --exclusive takes
  every GPU in the node while using one.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-exclusive-on-gpu-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITIONS = { gpu = true } -- shared GPU partitions

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.shared ~= slurm.JOB_SHARED_NONE then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if GPU_PARTITIONS[name] then
      return reject("--exclusive is not allowed in partition %s. Request the GPUs you need instead.", name)
    end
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
