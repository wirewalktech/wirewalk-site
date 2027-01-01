--[[
  single-node-partition-guard.lua
  Keep multi-node jobs out of serial partitions

  Reject jobs asking for more than one node in partitions meant for
  single-node work, with a message that names the partition to use instead.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/single-node-partition-guard/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SERIAL = { debug = true, bigmem = true } -- single-node partitions
local MULTI_NODE_PARTITION = "batch" -- where to send people

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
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
  if node_count(job_desc) <= 1 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if SERIAL[name] then
      return reject("Partition %s is for single-node jobs. Use %s for multi-node work.", name, MULTI_NODE_PARTITION)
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
