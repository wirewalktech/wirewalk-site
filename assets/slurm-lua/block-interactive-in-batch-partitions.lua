--[[
  block-interactive-in-batch-partitions.lua
  Block interactive jobs in batch-only partitions

  Reject salloc and srun allocations in partitions reserved for batch work
  and name the partition meant for interactive use.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-interactive-in-batch-partitions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BATCH_ONLY = { long = true, bigmem = true }
local INTERACTIVE_PARTITION = "debug"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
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
  if is_batch(job_desc) then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if BATCH_ONLY[name] then
      return reject("Partition %s only takes sbatch jobs. For an interactive session use -p %s.", name, INTERACTIVE_PARTITION)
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
