--[[
  reject-mixed-gpu-options.lua
  Reject jobs mixing several GPU options

  Reject requests that combine --gpus, --gpus-per-node and --gpus-per-task.
  The combinations are legal but nearly always mean the user copied flags
  from two examples.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-mixed-gpu-options/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local used = 0
  for _, tres in ipairs({ job_desc.tres_per_job or "", job_desc.tres_per_node or "",
                          job_desc.tres_per_task or "", job_desc.tres_per_socket or "" }) do
    if tres:find("gres/gpu", 1, true) then used = used + 1 end
  end
  if used > 1 then
    return reject("Use one of --gpus, --gpus-per-node, --gpus-per-task or --gpus-per-socket, not several.")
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
