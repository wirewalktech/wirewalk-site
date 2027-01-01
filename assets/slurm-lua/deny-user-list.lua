--[[
  deny-user-list.lua
  Reject submissions from users in a deny file

  Refuse jobs from users listed in a local file. Blocking someone takes
  effect at the next submission, with no accounting change and no
  reconfigure.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/deny-user-list/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DENY_FILE = "/etc/slurm/deny_users" -- one user name per line, # for comments
local CONTACT = "Contact hpc-help@example.org."

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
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

local function check(job_desc, part_list, uid, job_rec)
  local denied = read_list(DENY_FILE)
  if denied and denied[job_desc.user_name or ""] then
    slurm.log_info("job_submit: denied submission from %s", job_desc.user_name)
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "Your access to the batch system is suspended. %s", CONTACT)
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
