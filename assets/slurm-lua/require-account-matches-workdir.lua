--[[
  require-account-matches-workdir.lua
  Require the account to match the project directory

  Reject jobs run from one project's directory but charged to another
  project. Catches copied scripts that still carry the previous project's -A
  line.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-account-matches-workdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "^/projects/([%w_%-]+)"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account == nil or job_desc.work_dir == nil then return slurm.SUCCESS end
  local project = job_desc.work_dir:match(PATTERN)
  if project and project ~= job_desc.account then
    return reject("This job runs in /projects/%s but charges account %s. Fix -A or the directory.", project, job_desc.account)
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
