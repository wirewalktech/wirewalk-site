--[[
  cli-record-submission-history.lua
  Keep a per-user history of submissions

  Append each submission to a history file in the user's home directory:
  time, job id, command type, directory and script. Answers the question of
  where a job was submitted from.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-record-submission-history/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HISTORY_FILE = ".slurm_history"

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local script = options.argv and options.argv[1] or ""
  slurm.cli_store(0, string.format("%s\t%s\t%s", options["type"], os.getenv("PWD") or "?", script))
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local home, saved = os.getenv("HOME"), slurm.cli_retrieve(0)
  if home == nil or saved == nil then return slurm.SUCCESS end
  local fh = io.open(home .. "/" .. HISTORY_FILE, "a")
  if fh ~= nil then
    fh:write(string.format("%s\t%d\t%s\n", os.date("%Y-%m-%dT%H:%M:%S"), job_id, saved))
    fh:close()
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
