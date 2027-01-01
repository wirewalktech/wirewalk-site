--[[
  require-explicit-partition.lua
  Require every job to name a partition

  Reject jobs that rely on the default partition. On clusters with no
  sensible default this stops GPU and large-memory work from landing on the
  wrong nodes by accident.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-explicit-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition == nil then
    local names = {}
    for n in pairs(part_list) do names[#names + 1] = n end
    table.sort(names)
    return reject("Choose a partition with -p. Available to you: %s.", table.concat(names, ", "))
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
