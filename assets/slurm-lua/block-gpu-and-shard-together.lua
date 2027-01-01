--[[
  block-gpu-and-shard-together.lua
  Reject jobs asking for both gpu and shard GRES

  Reject requests that combine whole GPUs with shard (or MPS) slices. Slurm
  does not allow both on the same node and the resulting error does not say
  why.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-gpu-and-shard-together/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tres = (job_desc.tres_per_node or "") .. "," .. (job_desc.tres_per_job or "")
  local sliced = tres:find("gres/shard", 1, true) or tres:find("gres/mps", 1, true)
  if sliced and tres:find("gres/gpu", 1, true) then
    return reject("Ask for whole GPUs (gpu) or GPU slices (shard), not both in one job.")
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
