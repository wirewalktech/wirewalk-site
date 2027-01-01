--[[
  route-gpu-type-to-partition.lua
  Route GPU jobs to a partition by GPU model

  Pick the partition from the GPU model the job names, when the user gave no
  partition. One partition per GPU generation stays manageable without users
  memorizing the mapping.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-gpu-type-to-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_TYPE = { a100 = "gpu", t4 = "debug" } -- GPU model -> partition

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
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local t = gpu_type(job_desc)
  local target = t and BY_TYPE[t]
  if target then job_desc.partition = target end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
