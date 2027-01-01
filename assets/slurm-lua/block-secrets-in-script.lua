--[[
  block-secrets-in-script.lua
  Reject batch scripts that contain credentials

  Reject scripts with what look like hard-coded keys or passwords. Batch
  scripts are stored by the controller and in accounting when job script
  storage is on, where many people can read them.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-secrets-in-script/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SECRET_PATTERNS = {
  "AWS_SECRET_ACCESS_KEY%s*=%s*%S",
  "AKIA[A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9]",
  "%-%-%-%-%-BEGIN [A-Z ]*PRIVATE KEY",
  "[Pp][Aa][Ss][Ss][Ww][Oo][Rr][Dd]%s*=%s*['\"]?[^%s'\"$][^%s'\"]+",
  "ghp_[A-Za-z0-9]+",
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
    for _, pattern in ipairs(SECRET_PATTERNS) do
      if line:match(pattern) then
        return reject("Your script appears to contain a credential (%s...). Read it from a protected file instead.", line:sub(1, 24))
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
