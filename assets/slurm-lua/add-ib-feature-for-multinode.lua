--[[
  add-ib-feature-for-multinode.lua
  Require InfiniBand nodes for multi-node jobs

  Add the InfiniBand feature to multi-node jobs so MPI work never lands on
  Ethernet-only nodes in a mixed partition.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/add-ib-feature-for-multinode/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FABRIC_FEATURE = "ib"

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

-- AND a node feature onto whatever constraint the user already gave.
local function add_feature(job_desc, feature)
  if job_desc.features == nil or job_desc.features == "" then
    job_desc.features = feature
  elseif not string.find("&" .. job_desc.features .. "&", "&" .. feature .. "&", 1, true) then
    job_desc.features = "(" .. job_desc.features .. ")&" .. feature
  end
end

local function check(job_desc, part_list, uid, job_rec)
  if node_count(job_desc) > 1 then add_feature(job_desc, FABRIC_FEATURE) end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
