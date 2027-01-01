--[[
  cap-task-count.lua
  Cap the number of tasks per job

  Reject jobs with more tasks than a set ceiling. Protects slurmd and the
  launch tree from runaway --ntasks values typed by mistake.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-task-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TASKS = 8192 -- per job

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tasks = job_desc.num_tasks
  if tasks ~= slurm.NO_VAL and tasks > MAX_TASKS then
    return reject("--ntasks=%d is above the limit of %d tasks per job.", tasks, MAX_TASKS)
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
