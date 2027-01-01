--[[
  cli-require-account.lua
  Require --account in the Slurm client

  Refuse to submit without -A, with the error printed by the client. Steps
  launched inside an existing allocation are exempt because they inherit the
  job's account.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-require-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LIST_COMMAND = "sacctmgr -nP show assoc user=$USER format=account"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["account"] == nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("Specify the account to charge: -A <account>. List yours with: %s", LIST_COMMAND)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
