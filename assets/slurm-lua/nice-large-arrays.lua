--[[
  nice-large-arrays.lua
  Add a nice value to large job arrays

  Lower the priority of big job arrays a little by adding a nice value, so a
  ten-thousand-task array does not sit in front of everyone's single jobs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-large-arrays/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BIG_ARRAY = 1000 -- tasks
local ARRAY_NICE = 500 -- nice value added

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.array_inx == nil or job_desc.nice ~= slurm.NO_VAL then return slurm.SUCCESS end
  local lo, hi = job_desc.array_inx:match("^(%d+)%-(%d+)")
  if lo and tonumber(hi) - tonumber(lo) + 1 >= BIG_ARRAY then
    job_desc.nice = slurm.NICE_OFFSET + ARRAY_NICE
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
