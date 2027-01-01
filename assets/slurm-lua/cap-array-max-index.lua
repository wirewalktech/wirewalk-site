--[[
  cap-array-max-index.lua
  Reject array indexes above MaxArraySize

  Check the highest array index against MaxArraySize and explain the limit.
  Users are often surprised that --array=100000-100010 fails even though it
  has only eleven tasks.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-array-max-index/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_ARRAY_SIZE = 1001 -- MaxArraySize from slurm.conf

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local spec = job_desc.array_inx
  if spec == nil then return slurm.SUCCESS end
  local top = 0
  for n in spec:gsub("%%%d+$", ""):gmatch("%d+") do
    if tonumber(n) > top then top = tonumber(n) end
  end
  if top >= MAX_ARRAY_SIZE then
    return reject("Array index %d is too high. Indexes must be below %d no matter how many tasks there are.", top, MAX_ARRAY_SIZE)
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
