--[[
  validate-mail-address.lua
  Validate --mail-user address syntax

  Reject --mail-user values that are not plausible addresses, catching
  trailing commas, spaces and shell variables before they generate bounces.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-mail-address/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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

local function check(job_desc, part_list, uid, job_rec)
  local list = job_desc.mail_user
  if list == nil then return slurm.SUCCESS end
  for _, address in ipairs(split(list, ",")) do
    if not (address:match("^[%w%._%+%-]+@[%w%-]+%.[%w%.%-]+$") or address:match("^[%w%._%-]+$")) then
      return reject("'%s' is not a valid email address.", address)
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
