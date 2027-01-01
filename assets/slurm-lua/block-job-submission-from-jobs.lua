--[[
  block-job-submission-from-jobs.lua
  Block sbatch from inside running jobs

  Reject batch submissions made from compute nodes. Prevents fork-bomb style
  workflows where every job submits several more.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-job-submission-from-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local COMPUTE_PATTERN = "^node%d+"
local EXEMPT = { workflow = true } -- service users whose workflow engine needs it

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  local host = job_desc.alloc_node
  if is_batch(job_desc) and host ~= nil and host:match(COMPUTE_PATTERN) and not EXEMPT[job_desc.user_name or ""] then
    return reject("Jobs cannot submit other jobs on this cluster (submitted from %s). Use dependencies or arrays from the login node.", host)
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
