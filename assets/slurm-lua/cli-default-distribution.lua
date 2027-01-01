--[[
  cli-default-distribution.lua
  Default task distribution for srun

  Set a default --distribution for srun so ranks are laid out block-wise
  across nodes and cyclically across sockets, which suits most MPI codes
  better than the built-in default.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-distribution/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LAYOUT = "block:cyclic"

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "srun" then options["distribution"] = LAYOUT end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
