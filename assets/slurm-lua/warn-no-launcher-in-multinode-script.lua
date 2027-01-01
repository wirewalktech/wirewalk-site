--[[
  warn-no-launcher-in-multinode-script.lua
  Warn when a multi-node script never calls srun

  Flag multi-node batch jobs whose script contains no srun, mpirun or
  mpiexec. Without a launcher the script runs on the first node only and the
  rest sit idle.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-no-launcher-in-multinode-script/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) or node_count(job_desc) < 2 then return slurm.SUCCESS end
  local s = job_desc.script
  if not (s:find("srun", 1, true) or s:find("mpirun", 1, true) or s:find("mpiexec", 1, true)) then
    note("This job asks for %d nodes but the script never calls srun or mpirun, so only the first node will do any work.",
         node_count(job_desc))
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
