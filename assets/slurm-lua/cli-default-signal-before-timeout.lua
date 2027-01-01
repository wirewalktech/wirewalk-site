--[[
  cli-default-signal-before-timeout.lua
  Send batch jobs a signal before the time limit

  Default sbatch to --signal=B:USR1@120 so the batch shell gets SIGUSR1 two
  minutes before the time limit. Scripts that trap it can checkpoint;
  scripts that do not are unaffected.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-signal-before-timeout/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SIGNAL = "B:USR1@120" -- signal the batch shell 120 seconds before the limit

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "sbatch" then options["signal"] = SIGNAL end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
