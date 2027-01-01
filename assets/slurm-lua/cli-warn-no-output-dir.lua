--[[
  cli-warn-no-output-dir.lua
  Remind users that output directories are not created

  When --output names a subdirectory, remind the user that Slurm does not
  create it. A missing logs/ directory makes the job fail immediately with
  no log to explain why.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-no-output-dir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local out = options["output"]
  if options["type"] == "sbatch" and out ~= nil then
    local dir = out:match("^(.*)/[^/]*$")
    if dir ~= nil and dir ~= "" and not dir:find("%", 1, true) then
      client_note("Slurm does not create '%s'. Make sure it exists (mkdir -p %s) or the job will fail at start.", dir, dir)
    end
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
