--[[
  cli-default-partition-from-env.lua
  Take the default partition from an environment variable

  Use a site environment variable as the default partition, so login nodes
  or module files can steer users to different partitions without editing
  slurm.conf.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-partition-from-env/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ENV_NAME = "HPC_DEFAULT_PARTITION"

function slurm_cli_setup_defaults(options, early_pass)
  local wanted = os.getenv(ENV_NAME)
  if wanted ~= nil and wanted ~= "" then options["partition"] = wanted end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
