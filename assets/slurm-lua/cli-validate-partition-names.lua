--[[
  cli-validate-partition-names.lua
  Check partition names in the client

  Compare -p against the list of partitions and suggest the closest match
  for a near miss, so a typo is corrected at the prompt.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-validate-partition-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PARTITIONS = { batch = true, debug = true, gpu = true, long = true, bigmem = true }

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wanted = options["partition"]
  if wanted == nil then return slurm.SUCCESS end
  for name in wanted:gmatch("[^,]+") do
    if not PARTITIONS[name] then
      local hint = ""
      for known in pairs(PARTITIONS) do
        if known:lower() == name:lower() or known:sub(1, 3) == name:sub(1, 3) then hint = " Did you mean '" .. known .. "'?" end
      end
      return client_reject("Unknown partition '%s'.%s", name, hint)
    end
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
