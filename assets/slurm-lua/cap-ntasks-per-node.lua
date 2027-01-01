--[[
  cap-ntasks-per-node.lua
  Cap --ntasks-per-node at the node core count

  Reject --ntasks-per-node above the core count of a node, taking CPUs per
  task into account, before the scheduler has to work out that no node fits.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-ntasks-per-node/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CORES_PER_NODE = 64 -- cores on a standard node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tpn = job_desc.ntasks_per_node
  if tpn == slurm.NO_VAL16 then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if tpn * cpt > CORES_PER_NODE then
    return reject("%d tasks per node x %d CPUs per task needs %d cores; nodes have %d.", tpn, cpt, tpn * cpt, CORES_PER_NODE)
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
