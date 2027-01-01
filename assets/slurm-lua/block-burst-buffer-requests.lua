--[[
  block-burst-buffer-requests.lua
  Restrict burst buffer requests to approved accounts

  Reject burst buffer directives from accounts that have not been granted
  access to the fast storage tier.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-burst-buffer-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BB_ACCOUNTS = { physics = true, ["ai-lab"] = true }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.burst_buffer == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not BB_ACCOUNTS[account] then
    return reject("Account %s does not have burst buffer access. Remove the #BB or #DW lines, or request access.", account)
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
