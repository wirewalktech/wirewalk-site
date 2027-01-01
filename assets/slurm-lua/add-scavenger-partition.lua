--[[
  add-scavenger-partition.lua
  Add a preemptible partition to requeueable jobs

  Append the preemptible scavenger partition to jobs that allow requeue, so
  they can start early on idle owner nodes. Jobs that cannot be requeued are
  left alone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/add-scavenger-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCAVENGER = "long" -- preemptible partition name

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
  local names = partitions_of(job_desc)
  if #names ~= 1 or job_desc.requeue ~= 1 then return slurm.SUCCESS end
  if names[1] ~= SCAVENGER then
    job_desc.partition = names[1] .. "," .. SCAVENGER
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
