--[[
  job-submit-skeleton.lua
  A commented job_submit.lua starting template

  A minimal job_submit.lua with both required functions, the usual helper
  for rejecting with a message, and comments on the things that trip people
  up: unset values, modify semantics and logging.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/job-submit-skeleton/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXAMPLE_RULE = true -- set to false to accept everything

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Numeric fields the user did not set are not nil. They hold one of Slurm's
-- markers: slurm.NO_VAL (32-bit fields such as time_limit and min_nodes),
-- slurm.NO_VAL16 (16-bit fields such as cpus_per_task) or slurm.NO_VAL64.
-- String fields that are not set are nil.
local function is_set(value)
  return value ~= nil and value ~= slurm.NO_VAL and value ~= slurm.NO_VAL16 and value ~= slurm.NO_VAL64
end

-- Called for sbatch, salloc and srun allocation requests, inside slurmctld.
-- Return slurm.SUCCESS to accept, slurm.ERROR or a slurm.ESLURM_* code to reject.
function slurm_job_submit(job_desc, part_list, submit_uid)
  if EXAMPLE_RULE and not is_set(job_desc.time_limit) then
    return reject("Please set --time.")
  end
  -- Log with format strings; the log functions call string.format for you.
  slurm.log_debug("job_submit: uid=%d partition=%s", submit_uid, tostring(job_desc.partition))
  return slurm.SUCCESS
end

-- Called for scontrol update and similar changes. job_desc holds only the
-- fields being changed; job_rec is the job as it currently is (read-only).
function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
