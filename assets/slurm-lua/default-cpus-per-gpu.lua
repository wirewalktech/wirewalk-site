--[[
  default-cpus-per-gpu.lua
  Set default CPUs per GPU

  Give GPU jobs a sensible number of CPUs per GPU when they set no CPU
  count, so data loaders have cores to run on without the user knowing the
  node's core-to-GPU ratio.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-cpus-per-gpu/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CPUS_PER_GPU = 8 -- node cores divided by node GPUs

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

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) == 0 or job_desc.cpus_per_tres ~= nil then return slurm.SUCCESS end
  if job_desc.cpus_per_task ~= slurm.NO_VAL16 or job_desc.min_cpus ~= slurm.NO_VAL then return slurm.SUCCESS end
  job_desc.cpus_per_tres = "gres/gpu:" .. CPUS_PER_GPU
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
