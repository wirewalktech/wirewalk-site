--[[
  validate-reservation-exists.lua
  Reject jobs naming a reservation that does not exist

  Look the reservation name up in the controller's list and reject unknown
  names with the list of current ones. Catches stale --reservation lines
  left in scripts after a workshop.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-reservation-exists/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.reservation
  if name == nil then return slurm.SUCCESS end
  for one in name:gmatch("[^,]+") do
    if slurm.reservations[one] ~= nil then return slurm.SUCCESS end
  end
  local names = {}
  for n in pairs(slurm.reservations) do names[#names + 1] = n end
  table.sort(names)
  return reject_with(slurm.ESLURM_RESERVATION_INVALID, "Reservation '%s' does not exist. Current reservations: %s.",
                     name, #names > 0 and table.concat(names, ", ") or "none")
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
