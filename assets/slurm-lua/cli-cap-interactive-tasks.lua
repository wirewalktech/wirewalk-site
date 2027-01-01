--[[
  cli-cap-interactive-tasks.lua
  Cap task count for interactive commands

  Reject large --ntasks values on salloc and on srun outside an allocation,
  directing the user to sbatch for work of that size.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-cap-interactive-tasks/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TASKS = 16

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "sbatch" or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local tasks = tonumber(options["ntasks"] or "1") or 1
  if tasks > MAX_TASKS then
    return client_reject("Interactive sessions are limited to %d tasks. Submit larger runs with sbatch.", MAX_TASKS)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
