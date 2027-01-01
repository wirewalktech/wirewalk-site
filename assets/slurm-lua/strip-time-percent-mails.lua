--[[
  strip-time-percent-mails.lua
  Remove time-limit percentage notifications

  Drop the TIME_LIMIT_50, 80 and 90 notifications while keeping begin, end
  and fail. Each is one more message per job, and on long arrays they add up
  fast.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strip-time-percent-mails/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function clear_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value - bit end
  return value
end

local function check(job_desc, part_list, uid, job_rec)
  local m = job_desc.mail_type
  if m == 0 or m == slurm.NO_VAL16 then return slurm.SUCCESS end
  local cleaned = m
  for _, bit in ipairs({ slurm.MAIL_JOB_TIME50, slurm.MAIL_JOB_TIME80, slurm.MAIL_JOB_TIME890, slurm.MAIL_JOB_TIME100 }) do
    cleaned = clear_bit(cleaned, bit)
  end
  if cleaned ~= m then job_desc.mail_type = cleaned end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
