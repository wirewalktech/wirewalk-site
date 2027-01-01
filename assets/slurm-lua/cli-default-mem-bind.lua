--[[
  cli-default-mem-bind.lua
  Default srun memory binding to local

  Default --mem-bind=local for srun so each task allocates memory on its own
  NUMA node, avoiding slow remote-node memory access on multi-socket
  machines.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-mem-bind/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "srun" then options["mem-bind"] = "local" end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
