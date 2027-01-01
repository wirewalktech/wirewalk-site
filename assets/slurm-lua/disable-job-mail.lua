--[[
  disable-job-mail.lua
  Disable job email notifications

  Clear --mail-type on every submission for clusters with no outbound mail.
  Users are told once per submission so they do not wait for messages that
  will never arrive.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/disable-job-mail/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALTERNATIVE = "Use squeue or sacct to follow your job."

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.mail_type ~= 0 and job_desc.mail_type ~= slurm.NO_VAL16 then
    job_desc.mail_type = 0
    note("This cluster does not send job email. %s", ALTERNATIVE)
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
