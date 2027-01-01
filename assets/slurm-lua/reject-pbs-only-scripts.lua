--[[
  reject-pbs-only-scripts.lua
  Reject scripts that only have #PBS directives

  Reject scripts carrying #PBS directives and no #SBATCH ones. Slurm's
  partial PBS compatibility accepts them but drops the options it does not
  understand, with surprising results.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-pbs-only-scripts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HELP_URL = "https://slurm.schedmd.com/rosetta.html"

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
  local pbs, sbatch = false, false
  for line in script_lines(job_desc) do
    if line:match("^#PBS%s") then pbs = true end
    if line:match("^#SBATCH%s") then sbatch = true end
  end
  if pbs and not sbatch then
    return reject("This is a PBS script. Convert the #PBS lines to #SBATCH; see %s", HELP_URL)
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
