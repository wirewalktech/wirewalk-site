--[[
  default-mail-domain.lua
  Complete bare user names in --mail-user

  Append the site mail domain to --mail-user values that have no @, so
  notifications reach a real mailbox instead of bouncing off the
  controller's local MTA.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-mail-domain/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DOMAIN = "example.org"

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
  local out, changed = {}, false
  for _, address in ipairs(split(list, ",")) do
    if not address:find("@", 1, true) then address = address .. "@" .. DOMAIN; changed = true end
    out[#out + 1] = address
  end
  if changed then job_desc.mail_user = table.concat(out, ",") end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
