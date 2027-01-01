--[[
  require-license-for-application.lua
  Require a license request for licensed software

  Reject batch scripts that run a licensed application without a matching
  --licenses request, so Slurm can hold the job until a seat is free instead
  of letting it fail at start.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-license-for-application/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local APPS = {                         -- license name -> Lua pattern that shows the application is used
  matlab = "%f[%w]matlab%f[%W]",
  ansys  = "%f[%w]fluent%f[%W]",
}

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
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local have = job_desc.licenses or ""
  for license, pattern in pairs(APPS) do
    if job_desc.script:match(pattern) and not have:find(license, 1, true) then
      return reject("This script runs %s. Add --licenses=%s:1 so the job waits for a free license.", license, license)
    end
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
