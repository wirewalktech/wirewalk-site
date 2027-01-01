--[[
  default-cpu-architecture.lua
  Pin jobs to the default CPU architecture

  On clusters with both x86_64 and aarch64 nodes, add the default
  architecture feature to jobs that name neither, so binaries do not land on
  the wrong instruction set.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-cpu-architecture/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ARCHS = { "x86_64", "aarch64" } -- architecture feature names
local DEFAULT_ARCH = "x86_64"

-- AND a node feature onto whatever constraint the user already gave.
local function add_feature(job_desc, feature)
  if job_desc.features == nil or job_desc.features == "" then
    job_desc.features = feature
  elseif not string.find("&" .. job_desc.features .. "&", "&" .. feature .. "&", 1, true) then
    job_desc.features = "(" .. job_desc.features .. ")&" .. feature
  end
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features or ""
  for _, arch in ipairs(ARCHS) do
    if want:find(arch, 1, true) then return slurm.SUCCESS end
  end
  add_feature(job_desc, DEFAULT_ARCH)
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
