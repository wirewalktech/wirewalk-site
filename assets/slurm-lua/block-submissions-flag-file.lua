--[[
  block-submissions-flag-file.lua
  Close the queue with a flag file

  Reject all user submissions while a flag file exists, showing the file's
  contents as the reason. Touch the file to close the queue and delete it to
  reopen; nothing else changes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-submissions-flag-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FLAG_FILE = "/etc/slurm/queue_closed"
local DEFAULT_REASON = "Job submission is temporarily closed for maintenance."

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  if uid == 0 then return slurm.SUCCESS end
  local fh = io.open(FLAG_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local reason = fh:read("*l")
  fh:close()
  if reason == nil or reason == "" then reason = DEFAULT_REASON end
  return reject_with(slurm.ESLURM_SUBMISSIONS_DISABLED, "%s", reason)
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
