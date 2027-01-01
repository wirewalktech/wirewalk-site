--[[
  cap-array-throttle.lua
  Cap the array throttle value

  Lower an array's %N throttle when it is above the site maximum. Users keep
  control of concurrency below the cap, and nobody can ask for ten thousand
  tasks at once.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-array-throttle/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_THROTTLE = 200 -- simultaneous tasks

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Task count and throttle of an array spec such as "0-999%50" or "1,5,9-20:2".
-- Returns nil when the spec cannot be parsed.
local function array_size(spec)
  if spec == nil then return nil end
  local body, throttle = spec:match("^([^%%]+)%%(%d+)$")
  if not body then body = spec end
  local count = 0
  for part in string.gmatch(body, "[^,]+") do
    local lo, hi, step = part:match("^(%d+)%-(%d+):(%d+)$")
    if not lo then lo, hi = part:match("^(%d+)%-(%d+)$") end
    if lo then
      step = tonumber(step) or 1
      if step < 1 or tonumber(hi) < tonumber(lo) then return nil end
      count = count + math.floor((tonumber(hi) - tonumber(lo)) / step) + 1
    elseif part:match("^%d+$") then
      count = count + 1
    else
      return nil
    end
  end
  return count, tonumber(throttle)
end

local function check(job_desc, part_list, uid, job_rec)
  local count, throttle = array_size(job_desc.array_inx)
  if count and throttle and throttle > MAX_THROTTLE then
    job_desc.array_inx = job_desc.array_inx:gsub("%%%d+$", "%%" .. MAX_THROTTLE)
    note("Array throttle reduced from %d to %d.", throttle, MAX_THROTTLE)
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
