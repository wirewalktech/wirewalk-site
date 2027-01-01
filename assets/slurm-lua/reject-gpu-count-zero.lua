--[[
  reject-gpu-count-zero.lua
  Reject GPU requests with a count of zero

  Reject --gpus=0 and --gres=gpu:0. Some wrappers emit them when a variable
  is empty, and the job then runs without a GPU and fails an hour in.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-gpu-count-zero/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, tres in ipairs({ job_desc.tres_per_job or "", job_desc.tres_per_node or "", job_desc.tres_per_task or "" }) do
    for item in string.gmatch(tres, "[^,]+") do
      if item:match("^gres/gpu") and item:match(":0+$") then
        return reject("GPU count of 0 in '%s'. Remove the option or ask for at least one GPU.", item)
      end
    end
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
