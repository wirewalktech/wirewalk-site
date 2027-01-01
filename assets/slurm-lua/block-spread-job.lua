--[[
  block-spread-job.lua
  Remove --spread-job from submissions

  Clear the --spread-job flag, which spreads a job over as many nodes as
  possible. On a shared cluster it fragments every node it touches for
  little benefit.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-spread-job/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
local function has_bit(value, bit)
  return math.floor(value / bit) % 2 == 1
end

local function clear_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value - bit end
  return value
end

local function check(job_desc, part_list, uid, job_rec)
  if has_bit(job_desc.bitflags, slurm.SPREAD_JOB) then
    job_desc.bitflags = clear_bit(job_desc.bitflags, slurm.SPREAD_JOB)
    note("--spread-job is not available on this cluster and was ignored.")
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
