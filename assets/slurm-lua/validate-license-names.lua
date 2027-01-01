--[[
  validate-license-names.lua
  Reject unknown license names

  Check --licenses against the names configured on the cluster and list the
  valid ones on a mismatch. The stock error is a bare invalid license
  specification.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-license-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KNOWN = { matlab = true, ansys = true, comsol = true }
local KNOWN_NAMES = "ansys, comsol, matlab"

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.licenses
  if want == nil then return slurm.SUCCESS end
  for item in want:gmatch("[^,;|]+") do
    local name = item:match("^([^:@=]+)")
    if name and not KNOWN[name] then
      return reject_with(slurm.ESLURM_INVALID_LICENSES, "Unknown license '%s'. Available: %s.", name, KNOWN_NAMES)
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
