#!/usr/bin/env lua
--[[
  taskprolog-cuda-cache-path.lua
  Move the CUDA and framework caches to scratch

  For GPU tasks, export cache locations for the CUDA JIT, PyTorch and
  Hugging Face under the user's scratch space, keeping many gigabytes of
  cache out of home directories.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-cuda-cache-path/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH = "/scratch"
local CACHES = { CUDA_CACHE_PATH = "nv", TORCH_HOME = "torch", HF_HOME = "huggingface" }

local user = os.getenv("USER") or os.getenv("SLURM_JOB_USER")
if os.getenv("CUDA_VISIBLE_DEVICES") == nil or user == nil or not user:match("^[%w_%.%-]+$") then return end
local root = string.format("%s/%s/.cache", SCRATCH, user)
for name, sub in pairs(CACHES) do
  if os.getenv(name) == nil then print(string.format("export %s=%s/%s", name, root, sub)) end
end
