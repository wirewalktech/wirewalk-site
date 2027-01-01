--[[
  block-gpu-outside-gpu-partition.lua
  Reject GPU requests outside GPU partitions

  Reject a GPU request aimed at a partition with no GPUs, and name the right
  partition. Otherwise the job pends with an unhelpful reason such as
  ReqNodeNotAvail.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-gpu-outside-gpu-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITIONS = { gpu = true } -- partitions that have GPUs
local GPU_PARTITION_NAMES = "gpu" -- shown to the user

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Count GPUs in one TRES string such as "gres/gpu:2" or "gres/gpu:a100:4,gres/tmp:1".
local function gpus_in(tres)
  local total = 0
  if tres == nil then return 0 end
  for item in string.gmatch(tres, "[^,]+") do
    if item:match("^gres/gpu") or item:match("^gpu") then
      total = total + (tonumber(item:match("[:=](%d+)$")) or 1)
    end
  end
  return total
end

-- GPUs requested per node, per job, per task or per socket, whichever the
-- user used. Returns 0 for a CPU-only job. The figure is per unit, not a
-- job total.
local function gpu_count(job_desc)
  return math.max(gpus_in(job_desc.tres_per_node), gpus_in(job_desc.tres_per_job),
                  gpus_in(job_desc.tres_per_task), gpus_in(job_desc.tres_per_socket))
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

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  local names = partitions_of(job_desc)
  if #names == 0 then names = { default_partition(part_list) } end
  for _, name in ipairs(names) do
    if GPU_PARTITIONS[name] then return slurm.SUCCESS end
  end
  return reject("GPUs are only available in: %s. Add -p to your submission.", GPU_PARTITION_NAMES)
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
