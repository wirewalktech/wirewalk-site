--[[
  cli-warn-gpu-without-cpus.lua
  Warn about GPU jobs with a single CPU

  Point out GPU requests that leave the CPU count at one. Data loading then
  starves the GPU, and the user sees low utilization without knowing why.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-gpu-without-cpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SUGGESTED = 8

local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wants_gpu = options["gpus"] or options["gpus-per-node"] or (options["gres"] and options["gres"]:find("gpu", 1, true))
  if wants_gpu and options["cpus-per-task"] == nil and options["cpus-per-gpu"] == nil and options["ntasks"] == nil then
    client_note("You asked for GPUs but only one CPU. Most training jobs need several; try --cpus-per-gpu=%d.", SUGGESTED)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
