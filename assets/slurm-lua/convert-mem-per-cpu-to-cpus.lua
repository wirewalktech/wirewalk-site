--[[
  convert-mem-per-cpu-to-cpus.lua
  Raise CPUs per task to cover a large --mem-per-cpu

  When memory per CPU is above a core's share, raise cpus-per-task so the
  job is charged for the cores whose memory it takes, and lower memory per
  CPU to match. The total memory stays the same.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/convert-mem-per-cpu-to-cpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MB_PER_CORE = 4000 -- node memory divided by cores, in MB

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Memory request in MB as (amount, per_cpu). Returns nil when no memory
-- was requested.
local function mem_mb(job_desc)
  local per_cpu = job_desc.min_mem_per_cpu
  if per_cpu ~= nil and per_cpu ~= slurm.NO_VAL64 then return per_cpu, true end
  local per_node = job_desc.min_mem_per_node
  if per_node ~= nil and per_node ~= slurm.NO_VAL64 then return per_node, false end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local mem, per_cpu = mem_mb(job_desc)
  if not (mem and per_cpu) or mem <= MB_PER_CORE then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  local factor = math.ceil(mem / MB_PER_CORE)
  job_desc.cpus_per_task = cpt * factor
  job_desc.min_mem_per_cpu = math.ceil(mem / factor)
  note("Memory per CPU is above %d MB; CPUs per task raised from %d to %d.", MB_PER_CORE, cpt, cpt * factor)
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
