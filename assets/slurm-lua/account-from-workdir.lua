--[[
  account-from-workdir.lua
  Derive the account from the project directory

  Set the account from the job's working directory when it sits under a
  project tree such as /projects/NAME, so jobs launched from a project's
  space are charged to that project.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/account-from-workdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "^/projects/([%w_%-]+)" -- capture the account name from the path

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account ~= nil or job_desc.work_dir == nil then return slurm.SUCCESS end
  local project = job_desc.work_dir:match(PATTERN)
  if project then job_desc.account = project end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
