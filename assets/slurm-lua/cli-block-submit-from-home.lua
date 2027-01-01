--[[
  cli-block-submit-from-home.lua
  Refuse sbatch from the top of the home directory

  Reject sbatch when the current directory is the user's home directory
  itself, which fills with hundreds of slurm-*.out files. Subdirectories of
  home are fine.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-submit-from-home/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local pwd, home = os.getenv("PWD"), os.getenv("HOME")
  if options["type"] == "sbatch" and options["chdir"] == nil and options["output"] == nil and pwd ~= nil and pwd == home then
    return client_reject("Submit from a project or run directory, not from the top of your home directory.")
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
