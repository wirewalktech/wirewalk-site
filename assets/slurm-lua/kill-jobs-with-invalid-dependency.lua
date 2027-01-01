--[[
  kill-jobs-with-invalid-dependency.lua
  Cancel jobs whose dependency can never be met

  Set the kill-on-invalid-dependency flag on every job with a dependency,
  unless the user chose otherwise. Jobs waiting on a failed parent are
  cancelled instead of pending forever.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/kill-jobs-with-invalid-dependency/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
local function has_bit(value, bit)
  return math.floor(value / bit) % 2 == 1
end

local function set_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value end
  return value + bit
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.dependency ~= nil and not has_bit(job_desc.bitflags, slurm.NO_KILL_INV_DEP) then
    job_desc.bitflags = set_bit(job_desc.bitflags, slurm.KILL_INV_DEP)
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
