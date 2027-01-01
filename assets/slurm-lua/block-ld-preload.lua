--[[
  block-ld-preload.lua
  Reject batch jobs submitted with LD_PRELOAD set

  Reject sbatch submissions whose environment carries LD_PRELOAD. The
  variable follows the job into every process on the compute node and is a
  classic way to break MPI or hide activity.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-ld-preload/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env ~= nil and env.LD_PRELOAD ~= nil and env.LD_PRELOAD ~= "" then
    return reject("LD_PRELOAD is set in your environment (%s). Unset it before submitting, or set it inside the job script.", env.LD_PRELOAD)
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
