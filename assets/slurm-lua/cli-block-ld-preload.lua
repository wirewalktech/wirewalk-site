--[[
  cli-block-ld-preload.lua
  Refuse to submit with LD_PRELOAD set

  Stop submission in the client when LD_PRELOAD is set in the calling shell.
  Works for salloc and srun too, which a job_submit check on the batch
  environment cannot see.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-ld-preload/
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
  local preload = os.getenv("LD_PRELOAD")
  if preload ~= nil and preload ~= "" then
    return client_reject("LD_PRELOAD is set (%s) and would follow the job to the compute nodes. Unset it first.", preload)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
