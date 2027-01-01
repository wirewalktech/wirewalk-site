--[[
  validate-dependency-syntax.lua
  Validate --dependency strings at submit time

  Check the dependency expression for unknown keywords and malformed job ids
  and reject it with an example. Catches afterok=123 and similar mistakes
  with a readable message.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-dependency-syntax/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KINDS = { after = true, afterany = true, afterburstbuffer = true, aftercorr = true,
          afternotok = true, afterok = true, singleton = true }

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for term in dep:gmatch("[^,?]+") do
    local kind, rest = term:match("^(%a+):?(.*)$")
    if kind == nil or not KINDS[kind] then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Cannot read dependency '%s'. Example: --dependency=afterok:12345", term)
    end
    if kind ~= "singleton" then
      if rest == "" then return reject_with(slurm.ESLURM_DEPENDENCY, "Dependency '%s' needs a job id.", term) end
      for id in rest:gmatch("[^:]+") do
        if not id:match("^%d+[_%d%+]*$") then
          return reject_with(slurm.ESLURM_DEPENDENCY, "'%s' in dependency '%s' is not a job id.", id, term)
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
