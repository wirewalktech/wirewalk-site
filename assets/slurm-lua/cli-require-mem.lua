--[[
  cli-require-mem.lua
  Require a memory option in the client

  Fail sbatch and salloc at the prompt when none of --mem, --mem-per-cpu or
  --mem-per-gpu is given.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-require-mem/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  if options["mem"] == nil and options["mem-per-cpu"] == nil and options["mem-per-gpu"] == nil then
    return client_reject("No memory request. Add --mem=<size> or --mem-per-cpu=<size>.")
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
