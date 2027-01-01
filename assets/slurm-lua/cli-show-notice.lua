--[[
  cli-show-notice.lua
  Show a site notice in the client before submit

  Print the first lines of a notice file each time a user runs sbatch or
  salloc. Client-side, so it adds no work to the controller.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-show-notice/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NOTICE_FILE = "/etc/slurm/client_notice"
local MAX_LINES = 2

local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "srun" then return slurm.SUCCESS end
  local fh = io.open(NOTICE_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local shown = 0
  for line in fh:lines() do
    if shown < MAX_LINES and line:match("%S") then client_note("%s", line); shown = shown + 1 end
  end
  fh:close()
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
