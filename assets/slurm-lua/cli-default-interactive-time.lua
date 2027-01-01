--[[
  cli-default-interactive-time.lua
  Short default time for salloc and srun

  Give interactive commands a short default time limit while leaving sbatch
  to the partition default. Done on the client, so the limit shows up in the
  user's own -v output.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-interactive-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local INTERACTIVE_TIME = "01:00:00"

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "salloc" or options["type"] == "srun" then options["time"] = INTERACTIVE_TIME end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
