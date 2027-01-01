--[[
  cli-warn-large-request.lua
  Ask users to double-check very large requests

  Print a prominent note when the node or task count is far above typical,
  so a stray zero is noticed before the job sits at the top of the queue.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-large-request/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BIG_NODES = 64
local BIG_TASKS = 4096

local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local nodes = tonumber((options["nodes"] or ""):match("^(%d+)")) or 0
  local tasks = tonumber(options["ntasks"] or "0") or 0
  if nodes >= BIG_NODES or tasks >= BIG_TASKS then
    client_note("Large request: %d nodes, %d tasks. If that was a typo, cancel with scancel and resubmit.", nodes, tasks)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
