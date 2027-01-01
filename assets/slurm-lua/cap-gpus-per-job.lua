--[[
  cap-gpus-per-job.lua
  Cap total GPUs per Slurm job

  Limit the GPUs one job can hold, counting per-node requests across nodes
  and per-task requests across tasks, so no single submission takes the
  whole GPU pool.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpus-per-job/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPUS = 16 -- per job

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

-- Tasks requested, defaulting to 1 when --ntasks was not given.
local function task_count(job_desc)
  local n = job_desc.num_tasks
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  local total = math.max(gpus_in(job_desc.tres_per_job),
                         gpus_in(job_desc.tres_per_node) * node_count(job_desc),
                         gpus_in(job_desc.tres_per_task) * task_count(job_desc))
  if total > MAX_GPUS then
    return reject("This job asks for %d GPUs; the per-job limit is %d.", total, MAX_GPUS)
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
