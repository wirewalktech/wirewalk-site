--[[
  close-partition-on-date.lua
  Stop accepting jobs in a partition after a date

  Reject submissions to partitions that are being retired once their closing
  date has passed, and warn during the run-up. Jobs already queued are not
  touched.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/close-partition-on-date/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CLOSING = { long = "2027-01-31" } -- partition -> last day it accepts jobs
local REPLACEMENT = "batch"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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

local function check(job_desc, part_list, uid, job_rec)
  local today = os.date("%Y-%m-%d")
  for _, name in ipairs(partitions_of(job_desc)) do
    local closes = CLOSING[name]
    if closes then
      if today > closes then
        return reject("Partition %s was retired on %s. Use %s instead.", name, closes, REPLACEMENT)
      end
      note("Partition %s will be retired on %s. Please move to %s.", name, closes, REPLACEMENT)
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
