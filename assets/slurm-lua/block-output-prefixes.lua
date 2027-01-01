--[[
  block-output-prefixes.lua
  Block job output on forbidden filesystems

  Reject jobs whose stdout or stderr path sits under a forbidden prefix such
  as /tmp, /dev/shm or a read-only software tree, where the job would fail
  or fill node memory.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-output-prefixes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FORBIDDEN = { "/tmp/", "/dev/shm/", "/apps/", "/var/" } -- path prefixes

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "" }) do
    for _, prefix in ipairs(FORBIDDEN) do
      if path:sub(1, #prefix) == prefix then
        return reject("Job output cannot be written under %s (%s).", prefix, path)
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
