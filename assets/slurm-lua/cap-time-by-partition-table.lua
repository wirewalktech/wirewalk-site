--[[
  cap-time-by-partition-table.lua
  Apply per-partition time caps from a table

  Enforce time caps that are tighter than the partitions' own MaxTime, from
  a table in the script. Handy for a temporary squeeze before maintenance
  without touching slurm.conf.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-time-by-partition-table/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { gpu = 720, long = 4320 } -- minutes, by partition name

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    local cap = CAPS[name]
    if cap and (t == slurm.INFINITE or t > cap) then
      return reject("Partition %s is limited to %s for now.", name, fmt_time(cap))
    end
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
