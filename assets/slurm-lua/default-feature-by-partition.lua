--[[
  default-feature-by-partition.lua
  Add a default node feature per partition

  AND a feature onto every job in a partition that gave no constraint of its
  own, for example to keep jobs on the current CPU generation unless they
  ask for something else.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-feature-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULTS = { batch = "icelake", gpu = "a100" } -- partition -> feature

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.features ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and DEFAULTS[name] then job_desc.features = DEFAULTS[name] end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
