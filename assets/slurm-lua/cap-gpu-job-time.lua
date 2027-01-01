--[[
  cap-gpu-job-time.lua
  Cap time limits for GPU jobs

  Apply a shorter maximum walltime to jobs that request GPUs than to
  CPU-only jobs in the same partition, so scarce accelerators turn over.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpu-job-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPU_MINUTES = 1440 -- minutes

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

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_GPU_MINUTES) then
    return reject("GPU jobs are limited to %s. Checkpoint and resubmit for longer runs.", fmt_time(MAX_GPU_MINUTES))
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  local tres = job_desc.tres_per_node or job_rec.tres_per_node or job_rec.tres_per_job
  local t = job_desc.time_limit
  if tres ~= nil and tres:find("gpu", 1, true) and t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_GPU_MINUTES) then
    return reject("GPU jobs are limited to %s.", fmt_time(MAX_GPU_MINUTES))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
