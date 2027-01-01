--[[
  explain-qos-not-allowed.lua
  Explain which QOS a user may request

  Reject a QOS that is not attached to the user's association and list the
  ones that are. The stock error only says the QOS is invalid.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/explain-qos-not-allowed/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

-- Split "a,b,c" into { "a", "b", "c" }.
local function split(str, sep)
  local out = {}
  if str == nil then return out end
  for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
    out[#out + 1] = item
  end
  return out
end

local function contains(list, value)
  for _, v in ipairs(list) do
    if v == value then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  local qos, allowed = job_desc.qos, job_desc.assoc_qos
  if qos == nil or allowed == nil then return slurm.SUCCESS end
  if not contains(split(allowed, ","), qos) then
    return reject_with(slurm.ESLURM_INVALID_QOS, "QOS '%s' is not available to you. You can use: %s.", qos, allowed)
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
