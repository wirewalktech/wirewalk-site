--[[
  require-comment-for-urgent-qos.lua
  Require a justification for the urgent QOS

  Accept the urgent QOS only when the job carries a --comment explaining
  why. The comment ends up in accounting, so reviews of urgent usage have
  something to read.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-comment-for-urgent-qos/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local URGENT_QOS = "urgent"
local MIN_LENGTH = 15 -- shortest acceptable justification

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos == URGENT_QOS and (job_desc.comment == nil or #job_desc.comment < MIN_LENGTH) then
    return reject("QOS %s needs a reason: add --comment=\"why this is urgent\" (at least %d characters).", URGENT_QOS, MIN_LENGTH)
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
