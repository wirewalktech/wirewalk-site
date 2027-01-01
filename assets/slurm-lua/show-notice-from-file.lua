--[[
  show-notice-from-file.lua
  Show a site notice on every submission

  Print the contents of a small text file to each submitting user. A direct
  way to announce an upcoming outage or policy change to the people who are
  actually using the cluster.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/show-notice-from-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NOTICE_FILE = "/etc/slurm/submit_notice"
local MAX_LINES = 3 -- keep it short; people stop reading

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local fh = io.open(NOTICE_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local shown = 0
  for line in fh:lines() do
    if line:match("%S") and shown < MAX_LINES then
      note("%s", line)
      shown = shown + 1
    end
  end
  fh:close()
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
