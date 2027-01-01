--[[
  rate-limit-submissions.lua
  Rate-limit job submissions per user

  Limit each user to a number of submissions per time window, counted in the
  plugin's memory. Slows down runaway submit loops before they bury the
  controller.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/rate-limit-submissions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_SUBMITS = 60 -- submissions allowed per window, per user
local WINDOW_SECONDS = 60

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local seen = {} -- uid -> { start, count }; lives as long as the script stays loaded

local function check(job_desc, part_list, uid, job_rec)
  local now = os.time()
  local id = job_desc.user_id
  local entry = seen[id]
  if entry == nil or now - entry.start >= WINDOW_SECONDS then
    entry = { start = now, count = 0 }
    seen[id] = entry
  end
  entry.count = entry.count + 1
  if id ~= 0 and entry.count > MAX_SUBMITS then
    return reject_with(slurm.ESLURM_SUBMISSIONS_DISABLED,
                       "Too many submissions: more than %d in %d seconds. Use a job array, or wait a moment.", MAX_SUBMITS, WINDOW_SECONDS)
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
