--[[
  cap-mem-per-gpu.lua
  Cap memory per GPU

  Reject --mem-per-gpu above the node's memory share per GPU, so one job
  cannot take a single GPU together with all of the node's memory.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-mem-per-gpu/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MB_PER_GPU = 120000 -- MB

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local per_gpu = tonumber((job_desc.mem_per_tres or ""):match("gres/gpu:(%d+)"))
  if per_gpu and per_gpu > MAX_MB_PER_GPU then
    return reject("--mem-per-gpu=%dM is above the %dM limit per GPU.", per_gpu, MAX_MB_PER_GPU)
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
