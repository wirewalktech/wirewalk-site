--[[
  cli-cap-interactive-gpus.lua
  Cap GPUs for salloc and srun in the client

  Limit interactive GPU requests in the client, with the message shown right
  at the prompt where the user typed the command.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-cap-interactive-gpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPUS = 1

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "sbatch" or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local wanted = tonumber((options["gpus"] or ""):match("(%d+)$")) or tonumber((options["gres"] or ""):match("gpu[:%w_]-:?(%d+)$")) or 0
  if wanted > MAX_GPUS then
    return client_reject("Interactive sessions may use at most %d GPU(s); use sbatch for %d.", MAX_GPUS, wanted)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
