--[[
  cli-warn-pty-long-time.lua
  Warn about long interactive pty sessions

  Print advice when srun --pty is combined with a time limit over an hour.
  Long terminal sessions are fragile; a dropped connection kills the work.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-pty-long-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MINUTES = 60

local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "srun" and options["pty"] ~= nil and options["time"] ~= nil then
    local minutes = slurm.time_str2mins(options["time"])
    if minutes ~= slurm.NO_VAL and minutes > MAX_MINUTES then
      client_note("Interactive shells longer than %d minutes are fragile. Use sbatch, or run inside tmux on the login node.", MAX_MINUTES)
    end
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
