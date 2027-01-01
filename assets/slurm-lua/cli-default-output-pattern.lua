--[[
  cli-default-output-pattern.lua
  Default sbatch output file name pattern

  Change the default sbatch output name from slurm-%j.out to a pattern that
  includes the job name, so a directory of logs is readable at a glance.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-output-pattern/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "%x-%j.out" -- job name, then job id

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "sbatch" then options["output"] = PATTERN end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
