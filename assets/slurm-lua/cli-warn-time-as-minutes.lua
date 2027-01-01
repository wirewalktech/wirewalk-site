--[[
  cli-warn-time-as-minutes.lua
  Explain bare-number --time values

  When --time is a bare number, tell the user it was read as minutes and
  show the equivalent in days and hours. --time=24 meaning 24 minutes is a
  classic surprise.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-time-as-minutes/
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
  local value = options["time"]
  if value ~= nil and value:match("^%d+$") and tonumber(value) > 0 then
    local minutes = tonumber(value)
    client_note("--time=%s is read as %d minutes (%d h %02d min). Use HH:MM:SS or D-HH:MM for other units.",
                value, minutes, math.floor(minutes / 60), minutes % 60)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
