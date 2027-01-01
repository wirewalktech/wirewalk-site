--[[
  validate-feature-names.lua
  Reject unknown node feature names

  Check every name in --constraint against the list of features defined on
  the cluster and reject typos, which would otherwise leave the job pending
  forever.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-feature-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KNOWN = { icelake = true, skylake = true, a100 = true, ib = true, avx512 = true }
local KNOWN_NAMES = "a100, avx512, ib, icelake, skylake"

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  for name in want:gmatch("[%w_%-%.]+") do
    if not tonumber(name) and not KNOWN[name] then
      return reject_with(slurm.ESLURM_INVALID_FEATURE, "Unknown node feature '%s'. Known features: %s.", name, KNOWN_NAMES)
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
