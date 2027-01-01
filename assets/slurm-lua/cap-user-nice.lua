--[[
  cap-user-nice.lua
  Cap how much nice a user can add

  Limit user-supplied positive nice values. Extremely large values are
  sometimes used to park jobs forever, which leaves dead entries in the
  queue.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-user-nice/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_NICE = 10000

local function check(job_desc, part_list, uid, job_rec)
  local n = job_desc.nice
  if n ~= slurm.NO_VAL and n - slurm.NICE_OFFSET > MAX_NICE then
    job_desc.nice = slurm.NICE_OFFSET + MAX_NICE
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
