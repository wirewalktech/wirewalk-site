--[[
  pick-partition-by-walltime-fit.lua
  Pick the first partition whose MaxTime fits the job

  Walk an ordered list of partitions and choose the first one whose MaxTime
  covers the requested time limit, using the live partition settings instead
  of a copy in the script.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/pick-partition-by-walltime-fit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ORDER = { "debug", "batch", "long" } -- shortest MaxTime first

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if job_desc.partition ~= nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(ORDER) do
    local part = part_list[name]
    if part ~= nil and (part.max_time == slurm.INFINITE or (t ~= slurm.INFINITE and t <= part.max_time)) then
      job_desc.partition = name
      return slurm.SUCCESS
    end
  end
  return reject("No partition accepts a time limit that long.")
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
