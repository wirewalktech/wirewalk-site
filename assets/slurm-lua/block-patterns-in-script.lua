--[[
  block-patterns-in-script.lua
  Block batch scripts containing banned patterns

  Reject scripts that match any entry in a list of Lua patterns, each with
  its own explanation. A general tool for site rules such as no ssh to
  compute nodes or no nohup.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-patterns-in-script/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BANNED = {
  { pattern = "%f[%w]nohup%f[%W]", why = "nohup; the job is already detached" },
  { pattern = "%f[%w]sudo%f[%W]",  why = "sudo is not available on compute nodes" },
  { pattern = "%f[%w]ssh%s+node",  why = "ssh to compute nodes; use srun" },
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

-- Iterate over the lines of the batch script.
local function script_lines(job_desc)
  return string.gmatch(job_desc.script or "", "[^\r\n]+")
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") then
      for _, rule in ipairs(BANNED) do
        if line:match(rule.pattern) then
          return reject("Not allowed in batch scripts: %s (line: %s)", rule.why, line)
        end
      end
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
