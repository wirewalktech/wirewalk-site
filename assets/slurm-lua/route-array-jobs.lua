--[[
  route-array-jobs.lua
  Route job arrays to a high-throughput partition

  Send job arrays to a partition tuned for many small jobs when the user
  picked none, so thousands of array tasks do not slow scheduling for
  everyone else.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-array-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ARRAY_PARTITION = "batch" -- partition for array work

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition == nil and job_desc.array_inx ~= nil then
    job_desc.partition = ARRAY_PARTITION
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
