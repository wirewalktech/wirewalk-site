--[[
  cap-gpus-per-node.lua
  Cap GPUs requested per node

  Reject --gpus-per-node or --gres=gpu values above the number of GPUs in
  one node. No node could satisfy the request, and the job would pend
  indefinitely.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpus-per-node/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPUS_PER_NODE = 8 -- GPUs in the largest GPU node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local per_node = 0
  for item in string.gmatch(job_desc.tres_per_node or "", "[^,]+") do
    if item:match("^gres/gpu") then per_node = per_node + (tonumber(item:match(":(%d+)$")) or 1) end
  end
  if per_node > GPUS_PER_NODE then
    return reject("%d GPUs per node requested; nodes have %d.", per_node, GPUS_PER_NODE)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
