--[[
  auto-join-user-reservation.lua
  Put users into their reservation automatically

  When a running reservation lists the submitting user and the job names
  none, attach the job to it. Course participants do not need to remember
  --reservation.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/auto-join-user-reservation/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NAME_PATTERN = "^course" -- only reservations whose name matches are auto-joined

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  if job_desc.reservation ~= nil or job_desc.user_name == nil then return slurm.SUCCESS end
  local now = os.time()
  for name, resv in pairs(slurm.reservations) do
    if name:match(NAME_PATTERN) and resv.start_time <= now and resv.end_time > now and
       contains(split(resv.users or "", ","), job_desc.user_name) then
      job_desc.reservation = name
      note("Job placed in reservation %s.", name)
      return slurm.SUCCESS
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
