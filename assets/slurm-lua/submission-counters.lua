--[[
  submission-counters.lua
  Count submissions per user and log totals

  Keep an in-memory count of submissions per user and write the totals to
  the log every so many submissions. A cheap view of who drives scheduler
  load.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/submission-counters/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local REPORT_EVERY = 1000
local TOP = 5

local counts, total = {}, 0

local function check(job_desc, part_list, uid, job_rec)
  local user = job_desc.user_name or tostring(uid)
  counts[user] = (counts[user] or 0) + 1
  total = total + 1
  if total % REPORT_EVERY == 0 then
    local rows = {}
    for name, n in pairs(counts) do rows[#rows + 1] = { name = name, n = n } end
    table.sort(rows, function(x, y) return x.n > y.n end)
    local top = {}
    for i = 1, math.min(TOP, #rows) do top[#top + 1] = rows[i].name .. "=" .. rows[i].n end
    slurm.log_info("job_submit: %d submissions since load; top: %s", total, table.concat(top, " "))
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
