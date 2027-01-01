--[[
  deprioritize-gpu-hoarding.lua
  Add nice to jobs asking for many GPUs

  Add a nice value that grows with the number of GPUs requested, so one-GPU
  jobs are not stuck behind a wall of eight-GPU submissions from a single
  group.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/deprioritize-gpu-hoarding/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FREE_GPUS = 1 -- no penalty up to this many
local NICE_PER_GPU = 100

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
  local gpus = gpu_count(job_desc)
  if gpus > FREE_GPUS and job_desc.nice == slurm.NO_VAL then
    job_desc.nice = slurm.NICE_OFFSET + (gpus - FREE_GPUS) * NICE_PER_GPU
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
