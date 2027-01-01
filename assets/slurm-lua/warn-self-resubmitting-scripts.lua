--[[
  warn-self-resubmitting-scripts.lua
  Flag batch scripts that resubmit themselves

  Note in the controller log, and remind the user, when a script calls
  sbatch on itself. Chains without a stop condition are the usual source of
  runaway submission loops.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-self-resubmitting-scripts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Line in the slurmctld log.
local function info(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local s = job_desc.script
  if s:match("sbatch[^\n]*%$0") or s:match("sbatch[^\n]*%${?BASH_SOURCE") or s:match("sbatch[^\n]*%$SLURM_JOB_NAME") then
    note("This script resubmits itself. Make sure it has a stop condition; runaway chains will be cancelled.")
    info("job_submit: self-resubmitting script from user %s", tostring(job_desc.user_name))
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
