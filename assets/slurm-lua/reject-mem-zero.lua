--[[
  reject-mem-zero.lua
  Reject --mem=0 on shared partitions

  Refuse --mem=0, which asks for all memory on every allocated node. On
  partitions where nodes are shared it turns a one-core job into a
  whole-node job without saying so.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-mem-zero/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WHOLE_NODE_OK = { bigmem = true } -- partitions where --mem=0 is fine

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

-- Memory request in MB as (amount, per_cpu). Returns nil when no memory
-- was requested.
local function mem_mb(job_desc)
  local per_cpu = job_desc.min_mem_per_cpu
  if per_cpu ~= nil and per_cpu ~= slurm.NO_VAL64 then return per_cpu, true end
  local per_node = job_desc.min_mem_per_node
  if per_node ~= nil and per_node ~= slurm.NO_VAL64 then return per_node, false end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local mem, per_cpu = mem_mb(job_desc)
  if mem == 0 and not per_cpu then
    for _, name in ipairs(partitions_of(job_desc)) do
      if WHOLE_NODE_OK[name] then return slurm.SUCCESS end
    end
    return reject("--mem=0 takes all memory on the node. Ask for the memory you need, or use --exclusive.")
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
