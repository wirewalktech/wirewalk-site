--[[
  allow-user-list.lua
  Accept submissions only from an allow list

  Accept jobs only from users named in a local file, for early-access
  periods and acceptance testing. A missing file fails open and logs an
  error so a typo does not lock everyone out.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/allow-user-list/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOW_FILE = "/etc/slurm/allow_users"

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
  if uid == 0 then return slurm.SUCCESS end
  local allowed = read_list(ALLOW_FILE)
  if allowed == nil then
    slurm.log_error("job_submit: %s is missing; allowing all submissions", ALLOW_FILE)
    return slurm.SUCCESS
  end
  if not allowed[job_desc.user_name or ""] then
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "The cluster is open to early-access users only for now.")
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
