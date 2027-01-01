--[[
  feature-partition-conflicts.lua
  Reject features that do not exist in the partition

  Check requested features against a table of which features each partition
  has and reject impossible pairs such as an a100 constraint in the CPU
  partition.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/feature-partition-conflicts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PARTITION_FEATURES = {
  batch = { icelake = true, skylake = true, ib = true },
  gpu   = { a100 = true, t4 = true, ib = true },
}

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local have = name and PARTITION_FEATURES[name]
  if have == nil then return slurm.SUCCESS end
  for feature in want:gmatch("[%a_][%w_%-%.]*") do
    if not have[feature] then
      return reject_with(slurm.ESLURM_INVALID_FEATURE, "No node in partition %s has feature '%s'.", name, feature)
    end
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
