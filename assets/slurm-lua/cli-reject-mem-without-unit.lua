--[[
  cli-reject-mem-without-unit.lua
  Catch tiny --mem values missing a unit

  Reject --mem and --mem-per-cpu values that are small bare numbers, such as
  --mem=16. Slurm reads them as megabytes; the user nearly always meant
  gigabytes.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-reject-mem-without-unit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SMALLEST_MB = 256 -- bare numbers below this are treated as a missing unit

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  for _, key in ipairs({ "mem", "mem-per-cpu", "mem-per-gpu" }) do
    local value = options[key]
    if value ~= nil and value:match("^%d+$") and tonumber(value) > 0 and tonumber(value) < SMALLEST_MB then
      return client_reject("--%s=%s means %s MB. If you meant gigabytes, write --%s=%sG.", key, value, value, key, value)
    end
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
