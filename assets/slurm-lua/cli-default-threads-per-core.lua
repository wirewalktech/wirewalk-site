--[[
  cli-default-threads-per-core.lua
  Default --threads-per-core=1 in the client

  Default every request to one thread per core on hyperthreaded clusters.
  Users who want both hardware threads pass --threads-per-core=2.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-threads-per-core/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_cli_setup_defaults(options, early_pass)
  options["threads-per-core"] = "1"
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
