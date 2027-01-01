--[[
  cli-default-account-from-file.lua
  Read the default account from a per-user file

  Set the default account from a one-line file in the user's home directory,
  letting people switch their default project without asking an
  administrator to change the association.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-account-from-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FILE_NAME = ".slurm_default_account"

function slurm_cli_setup_defaults(options, early_pass)
  local home = os.getenv("HOME")
  if home == nil then return slurm.SUCCESS end
  local fh = io.open(home .. "/" .. FILE_NAME, "r")
  if fh == nil then return slurm.SUCCESS end
  local account = fh:read("*l")
  fh:close()
  if account ~= nil and account:match("^[%w_%-]+$") then options["account"] = account end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
