--[[
  cli-validate-constraint-names.lua
  Check --constraint feature names in the client

  Validate feature names in --constraint against the site's list while the
  user is still at the prompt, listing the valid names on a typo.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-validate-constraint-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FEATURES = { icelake = true, skylake = true, a100 = true, ib = true }
local FEATURE_NAMES = "a100, ib, icelake, skylake"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wanted = options["constraint"]
  if wanted == nil then return slurm.SUCCESS end
  for name in wanted:gmatch("[%a_][%w_%-%.]*") do
    if not FEATURES[name] then
      return client_reject("Unknown feature '%s' in --constraint. Valid: %s.", name, FEATURE_NAMES)
    end
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
