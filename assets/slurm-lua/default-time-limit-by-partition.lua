--[[
  default-time-limit-by-partition.lua
  Set a default time limit per partition

  Fill in a short default time limit when the user gave none, using a table
  keyed by partition. Unlike DefaultTime in slurm.conf the default is
  visible in the plugin and the user is told about it.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-time-limit-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULTS = { batch = 60, debug = 10, gpu = 120 } -- minutes, by partition name
local FALLBACK = 30 -- minutes, for partitions not listed

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.time_limit ~= slurm.NO_VAL then return slurm.SUCCESS end
  local part = job_desc.partition or default_partition(part_list)
  local mins = DEFAULTS[part] or FALLBACK
  job_desc.time_limit = mins
  note("No --time given; using %s for partition %s.", fmt_time(mins), part or "(default)")
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
