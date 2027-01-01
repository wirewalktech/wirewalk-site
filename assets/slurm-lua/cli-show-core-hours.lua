--[[
  cli-show-core-hours.lua
  Show the core-hours a job could consume

  Before submitting, print the maximum core-hours the request could use,
  from tasks, CPUs per task and time limit. Makes the cost of a request
  visible while it can still be changed.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-show-core-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["time"] == nil or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local minutes = slurm.time_str2mins(options["time"])
  if minutes == slurm.NO_VAL or minutes == slurm.INFINITE then return slurm.SUCCESS end
  local cpus = (tonumber(options["ntasks"] or "1") or 1) * (tonumber(options["cpus-per-task"] or "1") or 1)
  client_note("This request can use up to %.0f core-hours (%d CPUs x %s).", cpus * minutes / 60, cpus, options["time"])
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
