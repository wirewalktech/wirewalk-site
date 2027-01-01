--[[
  cap-license-count.lua
  Cap licenses requested per job

  Limit how many seats of any one license a single job may take, so one
  submission cannot hold the site's whole pool.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-license-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { ansys = 4 } -- license -> max per job
local DEFAULT_CAP = 2

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.licenses
  if want == nil then return slurm.SUCCESS end
  for item in want:gmatch("[^,;|]+") do
    local name, count = item:match("^([^:=]+)[:=](%d+)$")
    local cap = name and (CAPS[name] or DEFAULT_CAP)
    if cap and tonumber(count) > cap then
      return reject("%s %s licenses requested; a job may take at most %d.", count, name, cap)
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
