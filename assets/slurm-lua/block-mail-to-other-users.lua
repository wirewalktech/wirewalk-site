--[[
  block-mail-to-other-users.lua
  Allow job email only to the submitting user

  Reject --mail-user values that name anyone but the submitter. Stops users
  pointing thousands of job notifications at a colleague or a shared list.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-mail-to-other-users/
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
  local list, user = job_desc.mail_user, job_desc.user_name
  if list == nil or user == nil then return slurm.SUCCESS end
  for _, address in ipairs(split(list, ",")) do
    local localpart = address:match("^([^@]+)")
    if localpart ~= user then
      return reject("--mail-user must be your own address (%s), not %s.", user, address)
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
