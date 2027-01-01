--[[
  block-reservation-for-batch-arrays.lua
  Keep job arrays out of course reservations

  Reject job arrays submitted into training reservations. One participant's
  thousand-task array would take the nodes set aside for the whole class.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-reservation-for-batch-arrays/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NAME_PATTERN = "^course"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.reservation
  if name ~= nil and job_desc.array_inx ~= nil and name:match(NAME_PATTERN) then
    return reject("Job arrays are not allowed in reservation %s.", name)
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
