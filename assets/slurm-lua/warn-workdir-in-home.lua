--[[
  warn-workdir-in-home.lua
  Warn when a job runs from the home directory

  Accept the job but tell the user that home directories are small and slow,
  and point them at scratch. A softer alternative to rejecting outright.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-workdir-in-home/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HOME_PREFIX = "/home/"
local SCRATCH_HINT = "/scratch/$USER"

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir
  if dir ~= nil and dir:sub(1, #HOME_PREFIX) == HOME_PREFIX then
    note("This job runs from your home directory. Home is limited in size and speed; use %s for job data.", SCRATCH_HINT)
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
