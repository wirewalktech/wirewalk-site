--[[
  cap-array-task-time.lua
  Cap the time limit of array tasks

  Require array tasks to be short. Arrays are for many small pieces of work;
  long tasks multiplied by thousands turn into a reservation of the whole
  cluster.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-array-task-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TASK_MINUTES = 720

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.array_inx == nil then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_TASK_MINUTES then
    return reject("Array tasks must set --time of %s or less.", fmt_time(MAX_TASK_MINUTES))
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
