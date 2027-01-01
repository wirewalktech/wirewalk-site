--[[
  block-placeholder-jobs.lua
  Reject jobs that only sleep to hold resources

  Reject batch scripts whose only real command is a long sleep or an endless
  loop. They are used to hold nodes for later ssh access and waste the
  allocation.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-placeholder-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_COMMANDS = 3 -- scripts this short that contain a sleeper are rejected

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

-- Iterate over the lines of the batch script.
local function script_lines(job_desc)
  return string.gmatch(job_desc.script or "", "[^\r\n]+")
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local commands, sleeper = 0, false
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and line:match("%S") then
      commands = commands + 1
      if line:match("^%s*sleep%s+inf") or line:match("^%s*sleep%s+%d%d%d%d%d") or
         line:match("^%s*while%s+true") or line:match("^%s*tail%s+%-f%s+/dev/null") then
        sleeper = true
      end
    end
  end
  if sleeper and commands <= MAX_COMMANDS then
    return reject("Jobs that only wait (sleep, endless loops) are not allowed. Use salloc for interactive access.")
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
