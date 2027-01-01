--[[
  block-suspended-associations.lua
  Reject jobs from associations marked suspended

  Refuse submissions when the association's Comment field contains a keyword
  such as SUSPENDED. Gives administrators an on/off switch per user and
  account using sacctmgr alone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-suspended-associations/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KEYWORD = "SUSPENDED" -- looked for in the association comment, case-insensitive

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local comment = job_desc.assoc_comment
  if comment ~= nil and comment:upper():find(KEYWORD, 1, true) then
    return reject("Submissions for this account are suspended: %s", comment)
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
