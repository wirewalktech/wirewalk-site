--[[
  cli-block-root.lua
  Refuse to submit jobs as root

  Stop sbatch, salloc and srun when the calling user is root, unless an
  override variable is set. Saves administrators from launching test jobs
  with full privileges by habit.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-root/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local OVERRIDE = "SLURM_ALLOW_ROOT"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if os.getenv("USER") == "root" and os.getenv(OVERRIDE) ~= "1" then
    return client_reject("You are root. Submit as yourself, or set %s=1 if you mean it.", OVERRIDE)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
