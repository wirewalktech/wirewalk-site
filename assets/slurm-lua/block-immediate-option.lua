--[[
  block-immediate-option.lua
  Block --immediate on batch partitions

  Reject --immediate outside the interactive partition. The option cancels
  the request unless nodes are free right now and is often used in polling
  loops that hammer the controller.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-immediate-option/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local IMMEDIATE_OK_PARTITION = "debug"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- True when the request names the given partition (alone or in a list).
local function in_partition(job_desc, wanted)
  if job_desc.partition == nil then return false end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    if name == wanted then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.immediate ~= 0 and not in_partition(job_desc, IMMEDIATE_OK_PARTITION) then
    return reject("--immediate is only available in partition %s.", IMMEDIATE_OK_PARTITION)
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
