--[[
  block-users-over-quota.lua
  Reject jobs from users over their storage quota

  Refuse submissions from users named in an over-quota file that a nightly
  storage report writes. Jobs from a full account fail on the first write
  and leave half-written output.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-users-over-quota/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local OVER_QUOTA_FILE = "/var/lib/slurm/over_quota_users" -- written by your quota report
local QUOTA_COMMAND = "myquota"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  local over = read_list(OVER_QUOTA_FILE)
  if over and over[job_desc.user_name or ""] then
    return reject("You are over your storage quota, so new jobs would fail when they write output. Free some space and try again (check with: %s).", QUOTA_COMMAND)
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
