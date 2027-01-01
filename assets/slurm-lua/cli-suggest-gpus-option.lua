--[[
  cli-suggest-gpus-option.lua
  Suggest --gpus instead of --gres=gpu

  Tell users who write --gres=gpu:N about the newer --gpus family of
  options, which also enable --cpus-per-gpu and --mem-per-gpu.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-suggest-gpus-option/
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
  local gres = options["gres"]
  if gres ~= nil and gres:match("^gpu") and options["gpus"] == nil then
    client_note("Tip: --gpus-per-node=%s does the same as --gres=%s and works with --cpus-per-gpu and --mem-per-gpu.",
                gres:gsub("^gpu:?", ""), gres)
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
