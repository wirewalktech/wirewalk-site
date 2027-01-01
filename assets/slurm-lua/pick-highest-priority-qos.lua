--[[
  pick-highest-priority-qos.lua
  Pick the user's highest-priority QOS automatically

  When no QOS is requested, choose the one with the highest priority among
  those attached to the user's association, using the controller's own QOS
  priority values.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/pick-highest-priority-qos/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SKIP = { urgent = true } -- QOS names never chosen automatically

-- Split "a,b,c" into { "a", "b", "c" }.
local function split(str, sep)
  local out = {}
  if str == nil then return out end
  for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
    out[#out + 1] = item
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos ~= nil or job_desc.assoc_qos == nil then return slurm.SUCCESS end
  local best, best_prio = nil, -1
  for _, name in ipairs(split(job_desc.assoc_qos, ",")) do
    local prio = slurm.get_qos_priority(name)
    if not SKIP[name] and prio > best_prio then best, best_prio = name, prio end
  end
  if best then job_desc.qos = best end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
