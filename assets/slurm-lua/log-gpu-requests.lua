--[[
  log-gpu-requests.lua
  Log every GPU request

  Write a log line for each job that requests GPUs, with the model, count,
  account and time limit. Gives a demand record that is independent of what
  was eventually allocated.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-gpu-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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

-- GPU model named in the request ("a100" in "gres/gpu:a100:2"), or nil.
local function gpu_type(job_desc)
  local fields = { job_desc.tres_per_node, job_desc.tres_per_job,
                   job_desc.tres_per_task, job_desc.tres_per_socket }
  for i = 1, 4 do
    local tres = fields[i]
    if tres ~= nil then
      for item in string.gmatch(tres, "[^,]+") do
        local t = item:match("^gres/gpu:([%a_][%w_%-]*)") or item:match("^gpu:([%a_][%w_%-]*)")
        if t then return t end
      end
    end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local gpus = gpu_count(job_desc)
  if gpus > 0 then
    local t = job_desc.time_limit
    slurm.log_info("gpu_request: user=%s account=%s gpus=%d type=%s partition=%s time=%s",
                   tostring(job_desc.user_name), tostring(job_desc.account or job_desc.default_account), gpus,
                   gpu_type(job_desc) or "any", tostring(job_desc.partition),
                   (t == slurm.NO_VAL or t == slurm.INFINITE) and "none" or string.format("%d", t))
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
