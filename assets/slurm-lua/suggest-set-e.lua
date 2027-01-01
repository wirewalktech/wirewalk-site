--[[
  suggest-set-e.lua
  Suggest error handling in multi-step scripts

  Hint at 'set -e' when a bash script runs several commands with no error
  handling at all. Otherwise a failed first step is followed by hours of
  computing on missing input.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/suggest-set-e/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_COMMANDS = 4 -- only hint on scripts with at least this many commands

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  local s = job_desc.script
  if not s:match("^#![^\n]*bash") then return slurm.SUCCESS end
  if s:match("set%s+%-[%a]*e") or s:find("||", 1, true) or s:find("$?", 1, true) or s:find("trap ", 1, true) then
    return slurm.SUCCESS
  end
  local commands = 0
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and line:match("%S") then commands = commands + 1 end
  end
  if commands >= MIN_COMMANDS then
    note("Tip: add 'set -e' near the top of your script so it stops at the first failed command.")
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
