--[[
  block-login-node-paths.lua
  Reject scripts that use login-node-only paths

  Reject scripts that refer to paths existing only on login nodes, such as a
  local software tree, and name the equivalent path that compute nodes can
  see.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-login-node-paths/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOGIN_ONLY = { ["/opt/login-tools/"] = "/apps/", ["/local/home/"] = "/home/" } -- login-only prefix -> replacement

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

-- Iterate over the lines of the batch script.
local function script_lines(job_desc)
  return string.gmatch(job_desc.script or "", "[^\r\n]+")
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") then
      for prefix, instead in pairs(LOGIN_ONLY) do
        if line:find(prefix, 1, true) then
          return reject("%s exists only on the login nodes. Use %s in batch jobs.", prefix, instead)
        end
      end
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
