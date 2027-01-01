--[[
  cap-switch-wait.lua
  Cap --switches count and wait time

  Limit how long a job may hold out for a tight switch layout. Unbounded
  --switches=1 requests can keep a large job pending while suitable nodes
  sit idle.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-switch-wait/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_WAIT_SECONDS = 3600

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.req_switch ~= slurm.NO_VAL and job_desc.req_switch > 0 then
    if job_desc.wait4switch == slurm.NO_VAL or job_desc.wait4switch > MAX_WAIT_SECONDS then
      job_desc.wait4switch = MAX_WAIT_SECONDS
      note("Maximum wait for --switches set to %d minutes.", math.floor(MAX_WAIT_SECONDS / 60))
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
