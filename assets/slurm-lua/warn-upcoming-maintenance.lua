--[[
  warn-upcoming-maintenance.lua
  Warn when a job overlaps a maintenance reservation

  Compare the job's time limit with the start of the next maintenance
  reservation and tell the user when it cannot finish in time, along with
  the longest limit that would still fit.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-upcoming-maintenance/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAINT_WORD = "maint" -- reservations whose name contains this are treated as maintenance

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or job_desc.reservation ~= nil then return slurm.SUCCESS end
  local now = os.time()
  for name, resv in pairs(slurm.reservations) do
    if name:lower():find(MAINT_WORD, 1, true) and resv.start_time > now then
      local fits = math.floor((resv.start_time - now) / 60)
      if t == slurm.INFINITE or t > fits then
        note("Maintenance (%s) starts %s. This job cannot finish before then and will wait until it is over. To run sooner, use --time=%d or less.",
             name, os.date("%Y-%m-%d %H:%M", resv.start_time), fits)
        return slurm.SUCCESS
      end
    end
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
