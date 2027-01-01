--[[
  drop-begin-mail-for-short-jobs.lua
  Skip start notifications for short jobs

  Remove the BEGIN notification from jobs shorter than a few minutes. The
  start and end mails otherwise arrive together and double the mail volume
  for nothing.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/drop-begin-mail-for-short-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHORT_MINUTES = 10

-- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
local function has_bit(value, bit)
  return math.floor(value / bit) % 2 == 1
end

local function clear_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value - bit end
  return value
end

local function check(job_desc, part_list, uid, job_rec)
  local t, m = job_desc.time_limit, job_desc.mail_type
  if m == slurm.NO_VAL16 or t == slurm.NO_VAL or t > SHORT_MINUTES then return slurm.SUCCESS end
  if has_bit(m, slurm.MAIL_JOB_BEGIN) then
    job_desc.mail_type = clear_bit(m, slurm.MAIL_JOB_BEGIN)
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
