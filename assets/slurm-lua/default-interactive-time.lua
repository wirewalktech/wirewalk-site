--[[
  default-interactive-time.lua
  Set a short default time for interactive jobs

  Give interactive sessions a short default time limit when none is set,
  instead of the partition default meant for batch jobs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-interactive-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULT_MINUTES = 60

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) and job_desc.time_limit == slurm.NO_VAL then
    job_desc.time_limit = DEFAULT_MINUTES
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
