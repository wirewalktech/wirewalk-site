--[[
  block-nodelist-requests.lua
  Block --nodelist for ordinary users

  Reject --nodelist from non-administrators. Jobs pinned to named nodes
  defeat the scheduler and are a common cause of single nodes with long
  private queues.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-nodelist-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ADMIN_UIDS = { 900 } -- service accounts allowed to pin nodes, besides root

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- root and the listed service accounts skip the policy.
local function is_admin_uid(uid)
  if uid == 0 then return true end
  for _, id in ipairs(ADMIN_UIDS or {}) do
    if id == uid then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.req_nodes ~= nil and not is_admin_uid(uid) then
    return reject("--nodelist is not available. Use --constraint to choose a node type.")
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
