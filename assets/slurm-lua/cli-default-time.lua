--[[
  cli-default-time.lua
  Default --time in the Slurm client

  Give every submission a short default time limit on the client side.
  Because it is a default, any --time on the command line, in the script or
  in the environment overrides it.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULT_TIME = "60" -- minutes, or any --time format

function slurm_cli_setup_defaults(options, early_pass)
  options["time"] = DEFAULT_TIME
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
