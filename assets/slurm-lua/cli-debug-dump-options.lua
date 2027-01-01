--[[
  cli-debug-dump-options.lua
  Dump client options as JSON on demand

  When a debug environment variable is set, print every option the client is
  about to send, as JSON. Lets support staff see the fully merged result of
  defaults, script and command line.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-debug-dump-options/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEBUG_VAR = "SLURM_CLI_DEBUG"

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if os.getenv(DEBUG_VAR) == "1" then
    slurm.log_info("%s options: %s", options["type"], slurm.json_cli_options(options))
    slurm.log_info("environment: %s", slurm.json_env())
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
