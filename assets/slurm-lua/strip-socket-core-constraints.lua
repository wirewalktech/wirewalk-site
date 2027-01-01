--[[
  strip-socket-core-constraints.lua
  Remove socket and core layout constraints

  Clear --sockets-per-node and --cores-per-socket from requests. Copied from
  old scripts, they silently restrict a job to one node type and make it
  wait for no reason.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strip-socket-core-constraints/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local changed = false
  if job_desc.sockets_per_node ~= slurm.NO_VAL16 then job_desc.sockets_per_node = slurm.NO_VAL16; changed = true end
  if job_desc.cores_per_socket ~= slurm.NO_VAL16 then job_desc.cores_per_socket = slurm.NO_VAL16; changed = true end
  if changed then note("Socket and core layout options were removed; use --cpus-per-task and --constraint instead.") end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
