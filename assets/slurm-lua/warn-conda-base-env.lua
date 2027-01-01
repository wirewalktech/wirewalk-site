--[[
  warn-conda-base-env.lua
  Warn when a job is submitted from conda base

  Tell users who submit with the conda base environment active that it will
  be inherited by the job, which commonly shadows site MPI and compiler
  modules.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-conda-base-env/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env ~= nil and env.CONDA_DEFAULT_ENV == "base" then
    note("You submitted with conda 'base' active. The job inherits it and it can override site modules. Activate the environment you need inside the script.")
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
