--[[
  default-mail-on-failure.lua
  Send mail on failure when an address is given

  Turn on failure notifications for jobs that set --mail-user but no
  --mail-type. The user clearly wanted mail and otherwise gets none.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-mail-on-failure/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.mail_user ~= nil and (job_desc.mail_type == 0 or job_desc.mail_type == slurm.NO_VAL16) then
    job_desc.mail_type = slurm.MAIL_JOB_FAIL + slurm.MAIL_JOB_END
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
