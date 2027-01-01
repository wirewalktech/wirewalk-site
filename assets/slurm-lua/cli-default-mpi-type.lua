--[[
  cli-default-mpi-type.lua
  Default srun --mpi plugin

  Set the default --mpi type for srun on the client, for example pmix, so
  users of several MPI stacks do not each need MpiDefault to match their
  library.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-mpi-type/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MPI_TYPE = "pmix"

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "srun" then options["mpi"] = MPI_TYPE end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
