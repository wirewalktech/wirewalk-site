--[[
  restrict-submit-hosts.lua
  Accept jobs only from approved submit hosts

  Reject submissions that do not come from a login node, matched by host
  name pattern. Stops jobs being launched from personal workstations that
  happen to have a slurm.conf.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-submit-hosts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED_HOSTS = { "^login%d+", "^node%d+", "^ood%-" } -- Lua patterns; include compute nodes if jobs may submit jobs

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local host = job_desc.alloc_node
  if host == nil then return slurm.SUCCESS end
  for _, pattern in ipairs(ALLOWED_HOSTS) do
    if host:match(pattern) then return slurm.SUCCESS end
  end
  return reject_with(slurm.ESLURM_ACCESS_DENIED, "Jobs must be submitted from a login node, not from %s.", host)
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
