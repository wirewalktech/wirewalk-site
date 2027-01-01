--[[
  cli-default-cpu-bind.lua
  Default srun CPU binding to cores

  Set --cpu-bind=cores as the srun default, for clusters whose
  TaskPluginParam leaves binding off and whose users then wonder why MPI
  ranks wander between cores.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-cpu-bind/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BINDING = "cores"

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "srun" then options["cpu-bind"] = BINDING end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
