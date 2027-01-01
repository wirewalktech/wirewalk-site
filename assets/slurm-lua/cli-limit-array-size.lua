--[[
  cli-limit-array-size.lua
  Limit job array size in the client

  Check --array in sbatch against a maximum range and fail fast with a clear
  message, without a round trip to the controller.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-limit-array-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TASKS = 10000

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local spec = options["array"]
  if spec == nil then return slurm.SUCCESS end
  local lo, hi = spec:match("^(%d+)%-(%d+)")
  if lo and tonumber(hi) - tonumber(lo) + 1 > MAX_TASKS then
    return client_reject("--array=%s has more than %d tasks.", spec, MAX_TASKS)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
