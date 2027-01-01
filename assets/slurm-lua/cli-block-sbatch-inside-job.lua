--[[
  cli-block-sbatch-inside-job.lua
  Block sbatch from inside a running job

  Refuse sbatch when it is invoked from within a job, unless the user sets
  an override variable. A client-side guard against accidental recursive
  submission.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-sbatch-inside-job/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local OVERRIDE = "ALLOW_NESTED_SBATCH"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "sbatch" and os.getenv("SLURM_JOB_ID") ~= nil and os.getenv(OVERRIDE) ~= "1" then
    return client_reject("sbatch was called from inside job %s. If that is intended, set %s=1.", os.getenv("SLURM_JOB_ID"), OVERRIDE)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
