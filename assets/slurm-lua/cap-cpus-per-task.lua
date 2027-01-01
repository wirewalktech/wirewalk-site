--[[
  cap-cpus-per-task.lua
  Cap CPUs per task at the node core count

  Reject --cpus-per-task values larger than the cores on the biggest node. A
  single task cannot span nodes, so such a job can never start and would
  pend forever.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-cpus-per-task/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CORES = 128 -- cores on the largest node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local cpt = job_desc.cpus_per_task
  if cpt ~= slurm.NO_VAL16 and cpt > MAX_CORES then
    return reject("--cpus-per-task=%d is more than the %d cores on one node. A task cannot span nodes.", cpt, MAX_CORES)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
