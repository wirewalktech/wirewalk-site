--[[
  restrict-dependency-types.lua
  Allow only selected dependency types

  Accept only the dependency keywords the site supports and reject the rest
  by name, for example to keep aftercorr or singleton out of a cluster where
  they caused scheduling trouble.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-dependency-types/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED = { afterok = true, afterany = true, afternotok = true, after = true }
local ALLOWED_NAMES = "after, afterany, afternotok, afterok"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for term in dep:gmatch("[^,?]+") do
    local kind = term:match("^(%a+)")
    if kind and not ALLOWED[kind] then
      return reject("Dependency type '%s' is not enabled here. Allowed: %s.", kind, ALLOWED_NAMES)
    end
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
