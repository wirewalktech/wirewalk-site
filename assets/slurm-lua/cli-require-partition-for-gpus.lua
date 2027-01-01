--[[
  cli-require-partition-for-gpus.lua
  Require a partition when requesting GPUs

  Catch GPU requests that name no partition, in the client, and tell the
  user which partition has GPUs.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-require-partition-for-gpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITION = "gpu"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wants_gpu = options["gpus"] or options["gpus-per-node"] or options["gpus-per-task"] or
                    (options["gres"] and options["gres"]:find("gpu", 1, true))
  if wants_gpu and options["partition"] == nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("GPU jobs must name a GPU partition, for example -p %s.", GPU_PARTITION)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
