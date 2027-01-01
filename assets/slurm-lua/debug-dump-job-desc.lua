--[[
  debug-dump-job-desc.lua
  Dump the job request to the log for debugging

  Log the commonly used job_desc fields for submissions from selected users.
  A debugging aid for writing your own job_submit rules: see exactly what
  the plugin is handed.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/debug-dump-job-desc/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TRACE_USERS = { alice = true } -- users whose submissions are dumped
local FIELDS = { "account", "partition", "qos", "time_limit", "time_min", "num_tasks", "cpus_per_task", "min_cpus",
           "min_nodes", "max_nodes", "ntasks_per_node", "min_mem_per_cpu", "min_mem_per_node", "tres_per_job",
           "tres_per_node", "tres_per_task", "features", "array_inx", "dependency", "reservation", "licenses",
           "shared", "requeue", "nice", "priority", "bitflags", "mail_type", "work_dir", "std_out", "alloc_node" }

local function check(job_desc, part_list, uid, job_rec)
  if not TRACE_USERS[job_desc.user_name or ""] then return slurm.SUCCESS end
  for _, field in ipairs(FIELDS) do
    local value = job_desc[field]
    if type(value) == "number" then
      slurm.log_info("job_desc.%s = %.0f", field, value)
    elseif value ~= nil then
      slurm.log_info("job_desc.%s = %s", field, tostring(value))
    end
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
