--[[
  cap-dependency-count.lua
  Limit how many jobs one job may depend on

  Reject dependency lists longer than a set number of job ids. Very long
  lists are expensive for the scheduler to re-evaluate on every pass.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-dependency-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_DEPENDENCIES = 50

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  local ids = 0
  for _ in dep:gmatch("%d+[_%d]*") do ids = ids + 1 end
  if ids > MAX_DEPENDENCIES then
    return reject("%d job ids in --dependency; at most %d are allowed. Use a job array or singleton instead.", ids, MAX_DEPENDENCIES)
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
