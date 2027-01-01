--[[
  partition-from-reservation.lua
  Set the partition from the reservation

  When a job names a reservation but no partition, use the reservation's own
  partition. Saves users from the mismatch that leaves reservation jobs
  pending.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/partition-from-reservation/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil or job_desc.reservation == nil then return slurm.SUCCESS end
  local resv = slurm.reservations[job_desc.reservation]
  if resv ~= nil and resv.partition ~= nil then job_desc.partition = resv.partition end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
