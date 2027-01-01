--[[
  default-gpu-type.lua
  Add a default GPU model to untyped requests

  Rewrite an untyped per-node GPU request to name the cluster's
  general-purpose model, keeping the scarce high-end GPUs for jobs that ask
  for them by name.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-gpu-type/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULT_TYPE = "t4" -- model given to requests that name none

local function check(job_desc, part_list, uid, job_rec)
  local tres = job_desc.tres_per_node
  if tres == nil then return slurm.SUCCESS end
  local rewritten, count = tres:gsub("gres/gpu:(%d+)", "gres/gpu:" .. DEFAULT_TYPE .. ":%1")
  if count == 0 and (tres == "gres/gpu" or tres:match("gres/gpu,") or tres:match("gres/gpu$")) then
    rewritten, count = tres:gsub("gres/gpu([,]?)", "gres/gpu:" .. DEFAULT_TYPE .. ":1%1", 1)
  end
  if count > 0 then job_desc.tres_per_node = rewritten end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
