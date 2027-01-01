--[[
  cli-block-scripts-from-tmp.lua
  Refuse batch scripts stored in /tmp

  Reject sbatch when the script path is under /tmp or another node-local
  directory. The script is copied at submit time, but everything it refers
  to next to itself will be missing on the node.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-scripts-from-tmp/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOCAL_PREFIXES = { "/tmp/", "/var/tmp/", "/dev/shm/" }

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] ~= "sbatch" or options.argv == nil then return slurm.SUCCESS end
  local script = options.argv[1] or ""
  for _, prefix in ipairs(LOCAL_PREFIXES) do
    if script:sub(1, #prefix) == prefix then
      return client_reject("%s is on this login node's local disk. Keep job scripts on a shared filesystem.", script)
    end
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
