--[[
  cli-block-srun-outside-allocation.lua
  Block bare srun on login nodes

  Reject srun when it is run outside an allocation, pointing the user to
  salloc or sbatch. Stops srun being used as a way to start work straight
  from the login node.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-srun-outside-allocation/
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
  if options["type"] == "srun" and os.getenv("SLURM_JOB_ID") == nil and options["pty"] == nil then
    return client_reject("Run srun inside a job. Use sbatch for batch work or salloc for an interactive allocation.")
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
