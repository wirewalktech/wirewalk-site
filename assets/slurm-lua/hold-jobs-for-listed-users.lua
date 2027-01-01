--[[
  hold-jobs-for-listed-users.lua
  Submit jobs from listed users in held state

  Hold every job from users named in a file, for example new accounts
  waiting for training or users under investigation. Edit the file; no
  reconfigure is needed.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/hold-jobs-for-listed-users/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HOLD_FILE = "/etc/slurm/held_users" -- one user name per line

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Read a one-entry-per-line file into a set. Blank lines and # comments are
-- skipped. Returns nil when the file cannot be opened.
local function read_list(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local set = {}
  for line in fh:lines() do
    local item = line:match("^%s*([^#%s]+)")
    if item then set[item] = true end
  end
  fh:close()
  return set
end

-- Submit the job held (priority 0) so an administrator has to release it.
local function hold(job_desc)
  job_desc.priority = 0
end

local function check(job_desc, part_list, uid, job_rec)
  local held = read_list(HOLD_FILE)
  if held and held[job_desc.user_name or ""] then
    hold(job_desc)
    note("Your jobs are currently held by the HPC team. Please contact support.")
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
