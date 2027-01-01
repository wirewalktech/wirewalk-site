--[[
  block-workdir-in-others-home.lua
  Block jobs started from another user's home

  Reject jobs whose working directory is inside a different user's home
  directory. Output and core files would land in someone else's quota.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-workdir-in-others-home/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dir, user = job_desc.work_dir, job_desc.user_name
  if dir == nil or user == nil or uid == 0 then return slurm.SUCCESS end
  local owner = dir:match("^/home/([^/]+)")
  if owner and owner ~= user then
    return reject("%s is %s's home directory. Run from your own space.", dir, owner)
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
