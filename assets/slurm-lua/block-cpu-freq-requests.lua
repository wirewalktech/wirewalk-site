--[[
  block-cpu-freq-requests.lua
  Block user --cpu-freq requests

  Refuse --cpu-freq on submission. On clusters where the governor is managed
  centrally, user frequency requests either fail at launch or fight the
  power policy.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-cpu-freq-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.cpu_freq_min ~= slurm.NO_VAL or job_desc.cpu_freq_max ~= slurm.NO_VAL or
     job_desc.cpu_freq_gov ~= slurm.NO_VAL then
    return reject("--cpu-freq is managed by the site and cannot be set per job.")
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
