--[[
  cap-comment-length.lua
  Cap the length of job comments

  Truncate over-long --comment values. The field is stored in the accounting
  database when AccountingStoreFlags includes job_comment, and
  multi-kilobyte comments bloat it.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-comment-length/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_LENGTH = 200

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.comment ~= nil and #job_desc.comment > MAX_LENGTH then
    job_desc.comment = job_desc.comment:sub(1, MAX_LENGTH)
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
