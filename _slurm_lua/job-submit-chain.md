---
layout: script
title: "Run several job_submit.lua rule files in order"
seo_title: "Run several job_submit.lua rule files in order"
description: "Slurm loads exactly one job_submit.lua. This loader runs a list of single-purpose rule files one after another and stops at the first that rejects the..."
summary: "Slurm loads exactly one job_submit.lua. This loader runs a list of single-purpose rule files one after another and stops at the first that rejects the job, so each rule in this library can stay in its own file."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: framework
category_title: "Running several rules together"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "job-submit-chain.lua"
download: /assets/slurm-lua/job-submit-chain.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua run several job_submit.lua rule files in order", "slurm running several rules together", "job submit chain"]
related:
  - { slug: job-submit-skeleton, title: "A commented job_submit.lua starting template" }
  - { slug: reject-mixed-gpu-options, title: "Reject jobs mixing several GPU options" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download job-submit-chain.lua](/assets/slurm-lua/job-submit-chain.lua){: .download-link} 95 lines, Lua 5.1 to 5.4.

```lua
--[[
  job-submit-chain.lua
  Run several job_submit.lua rule files in order

  Slurm loads exactly one job_submit.lua. This loader runs a list of
  single-purpose rule files one after another and stops at the first that
  rejects the job, so each rule in this library can stay in its own file.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/job-submit-chain/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local RULE_DIR = "/etc/slurm/job_submit.d" -- local directory on the controller
local RULES = {                            -- run in this order; the first rejection wins
  "10-require-time-limit.lua",
  "20-clamp-time-limit.lua",
  "30-default-mem-per-cpu.lua",
}
local RELOAD_SECONDS = 60 -- how often rule files are re-read
local FAIL_CLOSED = false -- true: reject all jobs if any rule file cannot be loaded or crashes

local rules, loaded_at = {}, 0

local function load_rule(name)
  local path = RULE_DIR .. "/" .. name
  local env = setmetatable({}, { __index = _G })
  local chunk, err
  if setfenv then                       -- Lua 5.1
    chunk, err = loadfile(path)
    if chunk then setfenv(chunk, env) end
  else                                  -- Lua 5.2 and later
    chunk, err = loadfile(path, "t", env)
  end
  if not chunk then
    slurm.log_error("job_submit chain: cannot load %s: %s", path, tostring(err))
    return nil
  end
  local ok, run_err = pcall(chunk)
  if not ok then
    slurm.log_error("job_submit chain: %s failed while loading: %s", path, tostring(run_err))
    return nil
  end
  return { name = name, submit = env.slurm_job_submit, modify = env.slurm_job_modify }
end

-- Rule files are re-read every RELOAD_SECONDS, so edits go live without a restart.
local function current_rules()
  local now = os.time()
  if loaded_at ~= 0 and now - loaded_at < RELOAD_SECONDS then return rules, true end
  local fresh, complete = {}, true
  for _, name in ipairs(RULES) do
    local rule = load_rule(name)
    if rule then fresh[#fresh + 1] = rule else complete = false end
  end
  rules, loaded_at = fresh, now
  return rules, complete
end

local function run_all(which, ...)
  local list, complete = current_rules()
  if not complete and FAIL_CLOSED then
    slurm.log_user("Job submission is temporarily unavailable (policy files failed to load). Please tell the HPC team.")
    return slurm.ERROR
  end
  for _, rule in ipairs(list) do
    local fn = rule[which]
    if fn then
      local ok, rc = pcall(fn, ...)
      if not ok then
        slurm.log_error("job_submit chain: rule %s raised an error: %s", rule.name, tostring(rc))
        if FAIL_CLOSED then return slurm.ERROR end
      elseif rc ~= slurm.SUCCESS then
        return rc
      end
    end
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return run_all("submit", job_desc, part_list, submit_uid)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return run_all("modify", job_desc, job_rec, part_list, modify_uid)
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RULE_DIR` | `"/etc/slurm/job_submit.d"` | local directory on the controller |
| `RULES` | `table, see script` | run in this order; the first rejection wins |
| `RELOAD_SECONDS` | `60` | how often rule files are re-read |
| `FAIL_CLOSED` | `false` | true: reject all jobs if any rule file cannot be loaded or crashes |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| time_limit = 5000; 10-require-time-limit.lua holds the require-time-limit rule; 20-clamp-time-limit.lua holds the clamp-time-limit rule; 30-default-mem-per-cpu.lua holds the default-mem-per-cpu rule | accepted; time_limit = 2880; min_mem_per_cpu = 2000 |
| a request with nothing set; 10-require-time-limit.lua holds the require-time-limit rule; 20-clamp-time-limit.lua holds the clamp-time-limit rule; 30-default-mem-per-cpu.lua holds the default-mem-per-cpu rule | rejected (slurm.ERROR); min_mem_per_cpu left unset; message contains "No time limit given" |
| time_limit = 10; 30-default-mem-per-cpu.lua holds the default-mem-per-cpu rule; /etc/slurm/job_submit.d/20-clamp-time-limit.lua contains "this is not lua (" | accepted; min_mem_per_cpu = 2000 |
| time_limit = 10 | accepted; min_mem_per_cpu left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Order matters: put rules that fill in defaults before rules that check limits.
- Every rule runs for every submission. A few dozen small rules cost microseconds; rules that read files or scan slurm.jobs cost more.
- With FAIL_CLOSED = false a rule file with a syntax error is skipped and logged, and the remaining rules still run.

{% endraw %}
