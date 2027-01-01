--[[
  warn-output-on-node-local-disk.lua
  Warn when job output goes to node-local disk

  Tell the user when stdout is written under a node-local path. The file
  ends up on whichever compute node ran the job and is usually deleted by
  the epilog.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-output-on-node-local-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOCAL = { "/local/", "/localscratch/", "/mnt/nvme/" }

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local out = job_desc.std_out or ""
  for _, prefix in ipairs(LOCAL) do
    if out:sub(1, #prefix) == prefix then
      note("%s is on the compute node's local disk. You will not see that file from the login node.", out)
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
