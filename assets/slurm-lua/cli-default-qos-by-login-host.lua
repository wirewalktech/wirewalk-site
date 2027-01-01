--[[
  cli-default-qos-by-login-host.lua
  Default QOS from the login host name

  Pick the default QOS from the host the command runs on, for sites where
  teaching and research users log in to different nodes.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-qos-by-login-host/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_HOST_PREFIX = { ["teach-login"] = "teaching" }

function slurm_cli_setup_defaults(options, early_pass)
  local host = os.getenv("HOSTNAME") or ""
  for prefix, qos in pairs(BY_HOST_PREFIX) do
    if host:sub(1, #prefix) == prefix then options["qos"] = qos end
  end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
