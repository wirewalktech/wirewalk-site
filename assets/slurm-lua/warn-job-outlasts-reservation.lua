--[[
  warn-job-outlasts-reservation.lua
  Warn when a job is longer than its reservation

  Tell the user when the job's time limit runs past the end of the
  reservation it names. Such a job never starts inside the reservation and
  the reason shown is not obvious.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-job-outlasts-reservation/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local resv = job_desc.reservation and slurm.reservations[job_desc.reservation]
  local t = job_desc.time_limit
  if resv == nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  local start = math.max(os.time(), resv.start_time)
  local remaining = math.floor((resv.end_time - start) / 60)
  if t == slurm.INFINITE or t > remaining then
    note("Reservation %s has %d minutes left but this job asks for more. It will not start unless you lower --time.",
         job_desc.reservation, math.max(0, remaining))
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
