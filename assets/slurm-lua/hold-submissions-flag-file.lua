--[[
  hold-submissions-flag-file.lua
  Accept but hold jobs while a flag file exists

  While a flag file exists, accept submissions but place them on hold.
  Workflows keep submitting, nothing starts, and an administrator releases
  the backlog afterwards.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/hold-submissions-flag-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FLAG_FILE = "/etc/slurm/hold_new_jobs"

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Submit the job held (priority 0) so an administrator has to release it.
local function hold(job_desc)
  job_desc.priority = 0
end

local function check(job_desc, part_list, uid, job_rec)
  local fh = io.open(FLAG_FILE, "r")
  if fh == nil or uid == 0 then
    if fh then fh:close() end
    return slurm.SUCCESS
  end
  fh:close()
  hold(job_desc)
  note("The cluster is in maintenance. Your job was accepted and is on hold; it will be released when maintenance ends.")
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
