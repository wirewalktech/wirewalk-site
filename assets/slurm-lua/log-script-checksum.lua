--[[
  log-script-checksum.lua
  Log a checksum of each batch script

  Compute a simple checksum of the batch script and log it with the job
  owner. Identical checksums across users or over time show who is running
  the same workflow.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-script-checksum/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local a, b = 1, 0
  local script = job_desc.script
  for i = 1, #script do
    a = (a + script:byte(i)) % 65521
    b = (b + a) % 65521
  end
  slurm.log_info("job_submit: user=%s script_bytes=%d adler32=%04x%04x", tostring(job_desc.user_name), #script, b, a)
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
