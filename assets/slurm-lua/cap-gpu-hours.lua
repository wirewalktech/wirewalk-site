--[[
  cap-gpu-hours.lua
  Cap GPU-hours per Slurm job

  Limit GPUs multiplied by walltime for a single job. Long single-GPU jobs
  and short multi-GPU jobs both pass; week-long eight-GPU jobs do not.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpu-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPU_HOURS = 192 -- per job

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

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  local gpus = gpu_count(job_desc)
  if gpus == 0 or t == slurm.NO_VAL then return slurm.SUCCESS end
  if t == slurm.INFINITE then return reject("GPU jobs need a real time limit.") end
  if job_desc.tres_per_node ~= nil then gpus = gpus * node_count(job_desc) end
  local gpu_hours = gpus * t / 60
  if gpu_hours > MAX_GPU_HOURS then
    return reject("This job asks for %d GPU-hours; the per-job limit is %d.", math.floor(gpu_hours), MAX_GPU_HOURS)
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
