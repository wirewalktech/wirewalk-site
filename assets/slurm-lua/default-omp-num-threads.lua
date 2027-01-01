--[[
  default-omp-num-threads.lua
  Set OMP_NUM_THREADS from --cpus-per-task

  Set OMP_NUM_THREADS in the batch environment to the job's CPUs per task
  when the user has not set it. Threaded codes otherwise start one thread
  per core on the node and oversubscribe.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-omp-num-threads/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env == nil or env.OMP_NUM_THREADS ~= nil then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  env.OMP_NUM_THREADS = string.format("%d", cpt)
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
