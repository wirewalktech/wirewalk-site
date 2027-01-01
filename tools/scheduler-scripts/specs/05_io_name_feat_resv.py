NV = "@slurm.NO_VAL"
NV16 = "@slurm.NO_VAL16"
SH = "#!/bin/bash\nhostname\n"
NOW = 1798819200

J("block-output-prefixes", "Block job output on forbidden filesystems", "io-paths",
  """Reject jobs whose stdout or stderr path sits under a forbidden prefix such as /tmp, /dev/shm
  or a read-only software tree, where the job would fail or fill node memory.""",
  """
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "" }) do
    for _, prefix in ipairs(FORBIDDEN) do
      if path:sub(1, #prefix) == prefix then
        return reject("Job output cannot be written under %s (%s).", prefix, path)
      end
    end
  end
  """,
  cfg='FORBIDDEN = { "/tmp/", "/dev/shm/", "/apps/", "/var/" } -- path prefixes',
  tests=[({"std_out": "/dev/shm/out.log"}, "ERROR"), ({"std_err": "/tmp/e.log"}, "ERROR"), ({"std_out": "/scratch/a/out.log"}, "OK"), ({}, "OK")])

J("block-workdir-prefixes", "Block jobs started from forbidden directories", "io-paths",
  """Reject jobs whose working directory is under a path that compute nodes do not share or must
  not write to, such as /tmp or /root on the login node.""",
  """
  local dir = job_desc.work_dir or ""
  for _, prefix in ipairs(FORBIDDEN) do
    if dir == prefix or dir:sub(1, #prefix + 1) == prefix .. "/" then
      return reject("Jobs cannot run from %s. cd to your project or scratch directory and resubmit.", dir)
    end
  end
  """,
  cfg='FORBIDDEN = { "/tmp", "/root", "/var/tmp", "/dev/shm" }',
  tests=[({"work_dir": "/tmp/build"}, "ERROR"), ({"work_dir": "/tmp"}, "ERROR"), ({"work_dir": "/tmpfiles/x"}, "OK"), ({"work_dir": "/scratch/alice"}, "OK")])

J("require-workdir-on-scratch", "Require jobs to run from scratch or project space", "io-paths",
  """Accept only jobs whose working directory is on one of the filesystems meant for job I/O.
  Keeps heavy output off home directories that are small, backed up and slow.""",
  """
  local dir = job_desc.work_dir
  if dir == nil then return slurm.SUCCESS end
  for _, prefix in ipairs(ALLOWED) do
    if dir:sub(1, #prefix) == prefix then return slurm.SUCCESS end
  end
  return reject("Run jobs from %s, not from %s.", table.concat(ALLOWED, " or "), dir)
  """,
  cfg='ALLOWED = { "/scratch/", "/projects/" } -- filesystems intended for job I/O',
  tests=[({"work_dir": "/home/alice/run"}, "ERROR"), ({"work_dir": "/scratch/alice/run"}, "OK"), ({"work_dir": "/projects/p1"}, "OK")])

J("warn-output-without-jobid", "Warn when output file names lack the job id", "io-paths",
  """Remind users who set --output without %j that every run will overwrite the same file, which
  loses the log of the run they later need to debug.""",
  """
  local out = job_desc.std_out
  if out ~= nil and job_desc.array_inx == nil and not (out:find("%j", 1, true) or out:find("%J", 1, true) or out:find("%A", 1, true)) then
    note("--output=%s has no %%j in it, so each run overwrites the previous log. Example: myjob-%%j.out", out)
  end
  """,
  tests=[({"std_out": "run.log"}, "OK", None, {"msg": "overwrites"}), ({"std_out": "run-%j.log"}, "OK"), ({}, "OK")])

J("require-array-index-in-output", "Require %a in array job output names", "io-paths",
  """Reject array jobs whose --output pattern has neither %a nor %j. All tasks would write to one
  file at the same time and the result is unreadable.""",
  """
  local out = job_desc.std_out
  if job_desc.array_inx ~= nil and out ~= nil and not (out:find("%a", 1, true) or out:find("%j", 1, true) or out:find("%J", 1, true)) then
    return reject("Array jobs need %%a (task index) in --output, for example %s", EXAMPLE)
  end
  """,
  cfg='EXAMPLE = "logs/%x-%A_%a.out"',
  tests=[({"array_inx": "1-10", "std_out": "out.log"}, "ERROR"), ({"array_inx": "1-10", "std_out": "out-%A_%a.log"}, "OK"),
         ({"array_inx": "1-10"}, "OK"), ({"std_out": "out.log"}, "OK")])

J("cap-output-path-length", "Cap the length of output file paths", "io-paths",
  """Reject stdout and stderr paths longer than the filesystem allows once patterns are expanded,
  so the job does not fail at start with a path-too-long error.""",
  """
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "", job_desc.work_dir or "" }) do
    if #path > MAX_PATH then
      return reject("Path is %d characters long; keep paths under %d: %s...", #path, MAX_PATH, path:sub(1, 60))
    end
  end
  """,
  cfg="MAX_PATH = 1000 -- leave room below PATH_MAX (4096) for pattern expansion",
  tests=[({"std_out": "/scratch/" + "d/" * 600 + "o.log"}, "ERROR"), ({"std_out": "/scratch/o.log"}, "OK"), ({}, "OK")])

J("reject-spaces-in-paths", "Reject working directories with spaces", "io-paths",
  """Reject jobs whose working directory or output path contains spaces. Many HPC build systems and
  launch wrappers break on them in ways that are painful to track down.""",
  """
  for label, path in pairs({ ["working directory"] = job_desc.work_dir, ["--output"] = job_desc.std_out, ["--error"] = job_desc.std_err }) do
    if path ~= nil and path:find(" ", 1, true) then
      return reject("The %s contains a space ('%s'). Rename it; spaces break many HPC tools.", label, path)
    end
  end
  """,
  tests=[({"work_dir": "/home/alice/My Project"}, "ERROR"), ({"std_out": "my log.txt"}, "ERROR"), ({"work_dir": "/home/alice/proj"}, "OK")])

J("warn-workdir-in-home", "Warn when a job runs from the home directory", "io-paths",
  """Accept the job but tell the user that home directories are small and slow, and point them at
  scratch. A softer alternative to rejecting outright.""",
  """
  local dir = job_desc.work_dir
  if dir ~= nil and dir:sub(1, #HOME_PREFIX) == HOME_PREFIX then
    note("This job runs from your home directory. Home is limited in size and speed; use %s for job data.", SCRATCH_HINT)
  end
  """,
  cfg="""
  HOME_PREFIX = "/home/"
  SCRATCH_HINT = "/scratch/$USER"
  """,
  tests=[({"work_dir": "/home/alice/run"}, "OK", None, {"msg": "home directory"}), ({"work_dir": "/scratch/alice"}, "OK")])

J("block-workdir-in-others-home", "Block jobs started from another user's home", "io-paths",
  """Reject jobs whose working directory is inside a different user's home directory. Output and
  core files would land in someone else's quota.""",
  """
  local dir, user = job_desc.work_dir, job_desc.user_name
  if dir == nil or user == nil or uid == 0 then return slurm.SUCCESS end
  local owner = dir:match("^/home/([^/]+)")
  if owner and owner ~= user then
    return reject("%s is %s's home directory. Run from your own space.", dir, owner)
  end
  """,
  tests=[({"work_dir": "/home/bob/shared", "user_name": "alice"}, "ERROR"), ({"work_dir": "/home/alice/x", "user_name": "alice"}, "OK"),
         ({"work_dir": "/scratch/bob", "user_name": "alice"}, "OK")])

J("reject-tilde-in-output-path", "Reject ~ in output paths", "io-paths",
  """Reject --output and --error values starting with ~. Slurm does not expand the tilde, so the job
  would create a directory literally named ~ in the working directory.""",
  """
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "", job_desc.std_in or "" }) do
    if path:sub(1, 1) == "~" then
      return reject("Slurm does not expand '~' in %s. Write the full path, for example /home/%s/...", path, job_desc.user_name or "you")
    end
  end
  """,
  tests=[({"std_out": "~/logs/out.txt"}, "ERROR"), ({"std_out": "/home/alice/logs/out.txt"}, "OK"), ({}, "OK")])

J("reject-shell-variables-in-output-path", "Reject shell variables in #SBATCH output paths", "io-paths",
  """Reject output paths containing a dollar sign. Shell variables are not expanded in #SBATCH
  lines, so --output=$HOME/x.log creates a file with a literal $HOME in its name.""",
  """
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "" }) do
    if path:find("$", 1, true) then
      return reject("'%s' contains a shell variable, which Slurm will not expand. Use patterns such as %%j (job id), %%x (job name) and %%u (user).", path)
    end
  end
  """,
  tests=[({"std_out": "$HOME/out-$SLURM_JOB_ID.log"}, "ERROR"), ({"std_out": "/home/alice/out-%j.log"}, "OK"), ({}, "OK")])

J("warn-unknown-filename-patterns", "Warn about unknown % patterns in output names", "io-paths",
  """Flag percent codes in --output and --error that Slurm does not define. They are left in the
  file name as typed, which is rarely what the user wanted.""",
  """
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "" }) do
    for code in path:gmatch("%%%d*(.)") do
      if not KNOWN:find(code, 1, true) then
        note("'%%%s' in %s is not a Slurm filename pattern. Valid ones include %%j, %%x, %%u, %%N, %%A and %%a.", code, path)
      end
    end
  end
  """,
  cfg='KNOWN = "AaJjNnstux%" -- pattern letters defined by sbatch',
  tests=[({"std_out": "out-%d-%j.log"}, "OK", None, {"msg": "not a Slurm filename pattern"}), ({"std_out": "out-%4a-%A.log"}, "OK"), ({}, "OK")])

J("warn-output-on-node-local-disk", "Warn when job output goes to node-local disk", "io-paths",
  """Tell the user when stdout is written under a node-local path. The file ends up on whichever
  compute node ran the job and is usually deleted by the epilog.""",
  """
  local out = job_desc.std_out or ""
  for _, prefix in ipairs(LOCAL) do
    if out:sub(1, #prefix) == prefix then
      note("%s is on the compute node's local disk. You will not see that file from the login node.", out)
    end
  end
  """,
  cfg='LOCAL = { "/local/", "/localscratch/", "/mnt/nvme/" }',
  tests=[({"std_out": "/local/out.log"}, "OK", None, {"msg": "local disk"}), ({"std_out": "/scratch/out.log"}, "OK"), ({}, "OK")])

J("block-output-under-system-dirs", "Block job I/O paths under system directories", "io-paths",
  """Reject working directories and output paths under system locations such as /etc, /usr or /boot.
  Always a mistake, and on a misconfigured node potentially a damaging one.""",
  """
  for _, path in ipairs({ job_desc.work_dir or "", job_desc.std_out or "", job_desc.std_err or "" }) do
    local top = path:match("^/([^/]+)")
    if top and SYSTEM[top] then
      return reject("/%s is a system directory and cannot be used for job files (%s).", top, path)
    end
  end
  """,
  cfg="SYSTEM = { etc = true, usr = true, boot = true, bin = true, sbin = true, lib = true, lib64 = true, proc = true, sys = true }",
  tests=[({"work_dir": "/etc/slurm"}, "ERROR"), ({"std_out": "/usr/local/out"}, "ERROR"), ({"work_dir": "/scratch/x"}, "OK"), ({}, "OK")])

J("require-stderr-separate-for-arrays", "Keep array stderr in per-task files", "io-paths",
  """Reject array jobs that set --error without a task index pattern while stdout has one. Errors
  from all tasks would be mixed into a single file.""",
  """
  local err = job_desc.std_err
  if job_desc.array_inx ~= nil and err ~= nil and not (err:find("%a", 1, true) or err:find("%j", 1, true)) then
    return reject("--error=%s would mix errors from every array task. Add %%a or %%j to the name.", err)
  end
  """,
  tests=[({"array_inx": "1-5", "std_err": "err.log"}, "ERROR"), ({"array_inx": "1-5", "std_err": "err-%a.log"}, "OK"), ({"std_err": "err.log"}, "OK")])

# ------------------------------------------------------------- naming, mail
J("require-job-name", "Require a meaningful job name", "naming-mail",
  """Reject jobs with no name or with a throwaway name, so squeue and accounting reports show
  something a human can recognize.""",
  """
  local name = job_desc.name
  if name == nil or GENERIC[name:lower()] then
    return reject("Give the job a descriptive name with -J (not '%s').", name or "empty")
  end
  """,
  cfg="GENERIC = { test = true, job = true, run = true, a = true, x = true, sbatch = true, wrap = true }",
  tests=[({}, "ERROR"), ({"name": "test"}, "ERROR"), ({"name": "dft-relax-Si64"}, "OK")])

J("cap-job-name-length", "Cap the length of job names", "naming-mail",
  """Reject job names longer than a limit. Very long names break column layouts in monitoring tools
  and are sometimes used to smuggle data into accounting.""",
  """
  if job_desc.name ~= nil and #job_desc.name > MAX_LENGTH then
    return reject("Job name is %d characters; the limit is %d.", #job_desc.name, MAX_LENGTH)
  end
  """,
  cfg="MAX_LENGTH = 64",
  mod="same",
  tests=[({"name": "n" * 100}, "ERROR"), ({"name": "ok"}, "OK"), ({}, "OK")])

J("sanitize-job-name", "Replace awkward characters in job names", "naming-mail",
  """Replace spaces, quotes and shell metacharacters in job names with underscores, so names are
  safe in file patterns (%x), CSV exports and monitoring queries.""",
  """
  local name = job_desc.name
  if name == nil then return slurm.SUCCESS end
  local clean = name:gsub("[^%w%._%-%+=:@]", "_")
  if clean ~= name then job_desc.name = clean end
  """,
  mod="same",
  tests=[({"name": "my job (v2); rm -rf"}, "OK", {"name": "my_job__v2___rm_-rf"}), ({"name": "relax-Si64_v2.1"}, "OK", {"name": "relax-Si64_v2.1"}), ({}, "OK")])

J("prefix-job-name-with-account", "Prefix job names with the account", "naming-mail",
  """Prepend the charge account to each job name unless it is already there, so a plain squeue
  listing shows at a glance whose project each job belongs to.""",
  """
  local account = job_desc.account or job_desc.default_account
  local name = job_desc.name
  if account == nil or name == nil then return slurm.SUCCESS end
  if name:sub(1, #account + 1) ~= account .. SEPARATOR then
    job_desc.name = account .. SEPARATOR .. name
  end
  """,
  cfg='SEPARATOR = ":"',
  tests=[({"name": "relax", "account": "physics"}, "OK", {"name": "physics:relax"}), ({"name": "physics:relax", "account": "physics"}, "OK", {"name": "physics:relax"}),
         ({"account": "physics"}, "OK", {"name": "@unset"})])

J("strip-mail-for-large-arrays", "Turn off email for large job arrays", "naming-mail",
  """Clear mail notifications on arrays above a size threshold. One message per task from a
  ten-thousand-task array gets the site's mail relay blocklisted.""",
  """
  local count = array_size(job_desc.array_inx)
  if count and count > MAX_MAILING_TASKS and job_desc.mail_type ~= 0 and job_desc.mail_type ~= slurm.NO_VAL16 then
    job_desc.mail_type = 0
    note("Email notifications were turned off for this %d-task array.", count)
  end
  """,
  cfg="MAX_MAILING_TASKS = 20",
  tests=[({"array_inx": "1-1000", "mail_type": 6}, "OK", {"mail_type": 0}), ({"array_inx": "1-10", "mail_type": 6}, "OK", {"mail_type": 6}),
         ({"mail_type": 6}, "OK", {"mail_type": 6}), ({"array_inx": "1-1000"}, "OK")])

J("restrict-mail-domains", "Allow job email only to approved domains", "naming-mail",
  """Reject --mail-user addresses outside the organization's domains, so the cluster cannot be used
  to send mail to arbitrary external addresses.""",
  """
  local list = job_desc.mail_user
  if list == nil then return slurm.SUCCESS end
  for _, address in ipairs(split(list, ",")) do
    local domain = address:match("@(.+)$")
    if domain ~= nil and not DOMAINS[domain:lower()] then
      return reject("Job email can only go to %s addresses, not %s.", DOMAIN_NAMES, address)
    end
  end
  """,
  cfg="""
  DOMAINS = { ["example.org"] = true, ["students.example.org"] = true }
  DOMAIN_NAMES = "example.org"
  """,
  mod="same",
  tests=[({"mail_user": "alice@gmail.com"}, "ERROR"), ({"mail_user": "alice@example.org,bob@evil.test"}, "ERROR"),
         ({"mail_user": "alice@Example.org"}, "OK"), ({"mail_user": "alice"}, "OK"), ({}, "OK")])

J("default-mail-domain", "Complete bare user names in --mail-user", "naming-mail",
  """Append the site mail domain to --mail-user values that have no @, so notifications reach a
  real mailbox instead of bouncing off the controller's local MTA.""",
  """
  local list = job_desc.mail_user
  if list == nil then return slurm.SUCCESS end
  local out, changed = {}, false
  for _, address in ipairs(split(list, ",")) do
    if not address:find("@", 1, true) then address = address .. "@" .. DOMAIN; changed = true end
    out[#out + 1] = address
  end
  if changed then job_desc.mail_user = table.concat(out, ",") end
  """,
  cfg='DOMAIN = "example.org"',
  tests=[({"mail_user": "alice"}, "OK", {"mail_user": "alice@example.org"}), ({"mail_user": "a@x.org,bob"}, "OK", {"mail_user": "a@x.org,bob@example.org"}), ({}, "OK")])

J("default-mail-on-failure", "Send mail on failure when an address is given", "naming-mail",
  """Turn on failure notifications for jobs that set --mail-user but no --mail-type. The user
  clearly wanted mail and otherwise gets none.""",
  """
  if job_desc.mail_user ~= nil and (job_desc.mail_type == 0 or job_desc.mail_type == slurm.NO_VAL16) then
    job_desc.mail_type = slurm.MAIL_JOB_FAIL + slurm.MAIL_JOB_END
  end
  """,
  tests=[({"mail_user": "a@example.org"}, "OK", {"mail_type": 6}), ({"mail_user": "a@example.org", "mail_type": 1}, "OK", {"mail_type": 1}), ({}, "OK", {"mail_type": "@unset"})])

J("disable-job-mail", "Disable job email notifications", "naming-mail",
  """Clear --mail-type on every submission for clusters with no outbound mail. Users are told once
  per submission so they do not wait for messages that will never arrive.""",
  """
  if job_desc.mail_type ~= 0 and job_desc.mail_type ~= slurm.NO_VAL16 then
    job_desc.mail_type = 0
    note("This cluster does not send job email. %s", ALTERNATIVE)
  end
  """,
  cfg='ALTERNATIVE = "Use squeue or sacct to follow your job."',
  tests=[({"mail_type": 7}, "OK", {"mail_type": 0}), ({}, "OK")])

J("validate-mail-address", "Validate --mail-user address syntax", "naming-mail",
  """Reject --mail-user values that are not plausible addresses, catching trailing commas, spaces
  and shell variables before they generate bounces.""",
  """
  local list = job_desc.mail_user
  if list == nil then return slurm.SUCCESS end
  for _, address in ipairs(split(list, ",")) do
    if not (address:match("^[%w%._%+%-]+@[%w%-]+%.[%w%.%-]+$") or address:match("^[%w%._%-]+$")) then
      return reject("'%s' is not a valid email address.", address)
    end
  end
  """,
  tests=[({"mail_user": "$USER@example.org"}, "ERROR"), ({"mail_user": "alice @example.org"}, "ERROR"),
         ({"mail_user": "alice.b+hpc@example.org,bob"}, "OK"), ({}, "OK")])

J("cap-mail-recipients", "Limit the number of --mail-user recipients", "naming-mail",
  """Cap how many addresses a job may notify. Long recipient lists turn job mail into a group
  mailing list run from the scheduler.""",
  """
  if job_desc.mail_user ~= nil and #split(job_desc.mail_user, ",") > MAX_RECIPIENTS then
    return reject("At most %d email recipients per job.", MAX_RECIPIENTS)
  end
  """,
  cfg="MAX_RECIPIENTS = 2",
  tests=[({"mail_user": "a@x.org,b@x.org,c@x.org"}, "ERROR"), ({"mail_user": "a@x.org,b@x.org"}, "OK"), ({}, "OK")])

J("drop-begin-mail-for-short-jobs", "Skip start notifications for short jobs", "naming-mail",
  """Remove the BEGIN notification from jobs shorter than a few minutes. The start and end mails
  otherwise arrive together and double the mail volume for nothing.""",
  """
  local t, m = job_desc.time_limit, job_desc.mail_type
  if m == slurm.NO_VAL16 or t == slurm.NO_VAL or t > SHORT_MINUTES then return slurm.SUCCESS end
  if has_bit(m, slurm.MAIL_JOB_BEGIN) then
    job_desc.mail_type = clear_bit(m, slurm.MAIL_JOB_BEGIN)
  end
  """,
  cfg="SHORT_MINUTES = 10",
  tests=[({"time_limit": 5, "mail_type": 3}, "OK", {"mail_type": 2}), ({"time_limit": 600, "mail_type": 3}, "OK", {"mail_type": 3}), ({"time_limit": 5}, "OK")])

J("require-comment", "Require a --comment on every job", "naming-mail",
  """Reject jobs without a comment on clusters that use the comment field for a grant number or
  work description in usage reports.""",
  """
  if job_desc.comment == nil or not job_desc.comment:match("%S") then
    return reject("Add --comment=\\"%s\\" to your submission.", WHAT)
  end
  """,
  cfg='WHAT = "grant or work package"',
  tests=[({}, "ERROR"), ({"comment": "  "}, "ERROR"), ({"comment": "ERC-2026-114"}, "OK")])

J("cap-comment-length", "Cap the length of job comments", "naming-mail",
  """Truncate over-long --comment values. The field is stored in the accounting database when
  AccountingStoreFlags includes job_comment, and multi-kilobyte comments bloat it.""",
  """
  if job_desc.comment ~= nil and #job_desc.comment > MAX_LENGTH then
    job_desc.comment = job_desc.comment:sub(1, MAX_LENGTH)
  end
  """,
  cfg="MAX_LENGTH = 200",
  tests=[({"comment": "c" * 500}, "OK", {"comment": "c" * 200}), ({"comment": "short"}, "OK", {"comment": "short"}), ({}, "OK")])

J("require-ticket-in-comment", "Require a ticket number for restricted partitions", "naming-mail",
  """Accept jobs in selected partitions only when the comment carries a ticket reference, tying
  each use of scarce hardware to an approved request.""",
  """
  for _, name in ipairs(partitions_of(job_desc)) do
    if NEEDS_TICKET[name] and not (job_desc.comment or ""):match(TICKET_PATTERN) then
      return reject("Partition %s needs an approved request. Add --comment=%s", name, EXAMPLE)
    end
  end
  """,
  cfg="""
  NEEDS_TICKET = { bigmem = true }
  TICKET_PATTERN = "HPC%-%d+" -- Lua pattern
  EXAMPLE = "HPC-1234"
  """,
  tests=[({"partition": "bigmem"}, "ERROR"), ({"partition": "bigmem", "comment": "see HPC-2211"}, "OK"), ({"partition": "batch"}, "OK")])

J("block-mail-to-other-users", "Allow job email only to the submitting user", "naming-mail",
  """Reject --mail-user values that name anyone but the submitter. Stops users pointing thousands of
  job notifications at a colleague or a shared list.""",
  """
  local list, user = job_desc.mail_user, job_desc.user_name
  if list == nil or user == nil then return slurm.SUCCESS end
  for _, address in ipairs(split(list, ",")) do
    local localpart = address:match("^([^@]+)")
    if localpart ~= user then
      return reject("--mail-user must be your own address (%s), not %s.", user, address)
    end
  end
  """,
  tests=[({"mail_user": "bob@example.org", "user_name": "alice"}, "ERROR"), ({"mail_user": "alice@example.org", "user_name": "alice"}, "OK"),
         ({"mail_user": "alice", "user_name": "alice"}, "OK"), ({}, "OK")],
  caveats=["Assumes mail local parts equal cluster user names. Sites with first.last addresses need a lookup table instead."])

J("strip-time-percent-mails", "Remove time-limit percentage notifications", "naming-mail",
  """Drop the TIME_LIMIT_50, 80 and 90 notifications while keeping begin, end and fail. Each is one
  more message per job, and on long arrays they add up fast.""",
  """
  local m = job_desc.mail_type
  if m == 0 or m == slurm.NO_VAL16 then return slurm.SUCCESS end
  local cleaned = m
  for _, bit in ipairs({ slurm.MAIL_JOB_TIME50, slurm.MAIL_JOB_TIME80, slurm.MAIL_JOB_TIME890, slurm.MAIL_JOB_TIME100 }) do
    cleaned = clear_bit(cleaned, bit)
  end
  if cleaned ~= m then job_desc.mail_type = cleaned end
  """,
  tests=[({"mail_type": 2 + 64 + 128}, "OK", {"mail_type": 2}), ({"mail_type": 6}, "OK", {"mail_type": 6}), ({}, "OK")],
  caveats=["The 90% constant is spelled MAIL_JOB_TIME890 in the Slurm Lua API; the script uses that spelling on purpose."])

# ---------------------------------------------------------------- features
J("default-feature-by-partition", "Add a default node feature per partition", "features",
  """AND a feature onto every job in a partition that gave no constraint of its own, for example to
  keep jobs on the current CPU generation unless they ask for something else.""",
  """
  if job_desc.features ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and DEFAULTS[name] then job_desc.features = DEFAULTS[name] end
  """,
  cfg='DEFAULTS = { batch = "icelake", gpu = "a100" } -- partition -> feature',
  tests=[({}, "OK", {"features": "icelake"}), ({"partition": "gpu"}, "OK", {"features": "a100"}),
         ({"features": "skylake"}, "OK", {"features": "skylake"}), ({"partition": "debug"}, "OK", {"features": "@unset"})])

J("validate-feature-names", "Reject unknown node feature names", "features",
  """Check every name in --constraint against the list of features defined on the cluster and
  reject typos, which would otherwise leave the job pending forever.""",
  """
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  for name in want:gmatch("[%w_%-%.]+") do
    if not tonumber(name) and not KNOWN[name] then
      return reject_with(slurm.ESLURM_INVALID_FEATURE, "Unknown node feature '%s'. Known features: %s.", name, KNOWN_NAMES)
    end
  end
  """,
  cfg="""
  KNOWN = { icelake = true, skylake = true, a100 = true, ib = true, avx512 = true }
  KNOWN_NAMES = "a100, avx512, ib, icelake, skylake"
  """,
  tests=[({"features": "icelake&ib"}, "OK"), ({"features": "icelak"}, "ESLURM_INVALID_FEATURE"), ({"features": "[icelake*2&skylake*4]"}, "OK"), ({}, "OK")])

J("default-cpu-architecture", "Pin jobs to the default CPU architecture", "features",
  """On clusters with both x86_64 and aarch64 nodes, add the default architecture feature to jobs
  that name neither, so binaries do not land on the wrong instruction set.""",
  """
  local want = job_desc.features or ""
  for _, arch in ipairs(ARCHS) do
    if want:find(arch, 1, true) then return slurm.SUCCESS end
  end
  add_feature(job_desc, DEFAULT_ARCH)
  """,
  cfg="""
  ARCHS = { "x86_64", "aarch64" } -- architecture feature names
  DEFAULT_ARCH = "x86_64"
  """,
  tests=[({}, "OK", {"features": "x86_64"}), ({"features": "ib"}, "OK", {"features": "(ib)&x86_64"}), ({"features": "aarch64"}, "OK", {"features": "aarch64"})])

J("reject-complex-constraints", "Reject complex --constraint expressions", "features",
  """Allow simple AND lists in --constraint and reject OR, counts and bracket syntax, which are
  expensive to schedule and easy to get subtly wrong.""",
  """
  local want = job_desc.features
  if want ~= nil and want:find("[|%[%]%*%(%)]") then
    return reject("Only simple constraints are accepted (feature or feature&feature), not '%s'.", want)
  end
  """,
  tests=[({"features": "[a*2&b*4]"}, "ERROR"), ({"features": "a|b"}, "ERROR"), ({"features": "a&b"}, "OK"), ({}, "OK")],
  caveats=["Run before any script that adds features with parentheses, or their output will be rejected on scontrol update."])

J("add-ib-feature-for-multinode", "Require InfiniBand nodes for multi-node jobs", "features",
  """Add the InfiniBand feature to multi-node jobs so MPI work never lands on Ethernet-only nodes
  in a mixed partition.""",
  """
  if node_count(job_desc) > 1 then add_feature(job_desc, FABRIC_FEATURE) end
  """,
  cfg='FABRIC_FEATURE = "ib"',
  tests=[({"min_nodes": 4}, "OK", {"features": "ib"}), ({"min_nodes": 4, "features": "icelake"}, "OK", {"features": "(icelake)&ib"}),
         ({"min_nodes": 4, "features": "ib"}, "OK", {"features": "ib"}), ({}, "OK", {"features": "@unset"})])

J("block-nodelist-requests", "Block --nodelist for ordinary users", "features",
  """Reject --nodelist from non-administrators. Jobs pinned to named nodes defeat the scheduler and
  are a common cause of single nodes with long private queues.""",
  """
  if job_desc.req_nodes ~= nil and not is_admin_uid(uid) then
    return reject("--nodelist is not available. Use --constraint to choose a node type.")
  end
  """,
  cfg="ADMIN_UIDS = { 900 } -- service accounts allowed to pin nodes, besides root",
  mod="same",
  tests=[({"req_nodes": "node017"}, "ERROR"), ({"req_nodes": "node017"}, "OK", None, {"uid": 0}), ({"req_nodes": "node017"}, "OK", None, {"uid": 900}), ({}, "OK")])

J("cap-excluded-nodes", "Limit how many nodes a job may exclude", "features",
  """Reject --exclude lists that name more than a few nodes or use wide ranges. Excluding half the
  cluster is a back door to choosing nodes by hand.""",
  """
  local list = job_desc.exc_nodes
  if list == nil then return slurm.SUCCESS end
  local count = 0
  for item in list:gmatch("[^,]+") do
    local lo, hi = item:match("%[(%d+)%-(%d+)%]")
    if lo then count = count + tonumber(hi) - tonumber(lo) + 1 else count = count + 1 end
  end
  if count > MAX_EXCLUDED then
    return reject("--exclude names about %d nodes; at most %d may be excluded. Report bad nodes to the HPC team instead.", count, MAX_EXCLUDED)
  end
  """,
  cfg="MAX_EXCLUDED = 4",
  tests=[({"exc_nodes": "node[001-100]"}, "ERROR"), ({"exc_nodes": "node001,node002"}, "OK"), ({}, "OK")],
  caveats=["The count is an estimate. Comma lists inside brackets, such as node[1,3,5], are counted as single items."])

J("cap-switch-wait", "Cap --switches count and wait time", "features",
  """Limit how long a job may hold out for a tight switch layout. Unbounded --switches=1 requests
  can keep a large job pending while suitable nodes sit idle.""",
  """
  if job_desc.req_switch ~= slurm.NO_VAL and job_desc.req_switch > 0 then
    if job_desc.wait4switch == slurm.NO_VAL or job_desc.wait4switch > MAX_WAIT_SECONDS then
      job_desc.wait4switch = MAX_WAIT_SECONDS
      note("Maximum wait for --switches set to %d minutes.", math.floor(MAX_WAIT_SECONDS / 60))
    end
  end
  """,
  cfg="MAX_WAIT_SECONDS = 3600",
  tests=[({"req_switch": 1}, "OK", {"wait4switch": 3600}), ({"req_switch": 1, "wait4switch": 86400}, "OK", {"wait4switch": 3600}),
         ({"req_switch": 1, "wait4switch": 60}, "OK", {"wait4switch": 60}), ({}, "OK")])

J("prefer-newer-nodes", "Prefer newer nodes with a soft constraint", "features",
  """Set --prefer to the newest node generation for jobs that did not set it. The scheduler uses
  those nodes when they are free and falls back to older ones when they are not.""",
  """
  if job_desc.prefer == nil and job_desc.features == nil then
    job_desc.prefer = PREFERRED
  end
  """,
  cfg='PREFERRED = "icelake" -- feature on the nodes to try first',
  tests=[({}, "OK", {"prefer": "icelake"}), ({"features": "skylake"}, "OK", {"prefer": "@unset"}), ({"prefer": "x"}, "OK", {"prefer": "x"})],
  caveats=["--prefer needs a Slurm release that supports soft constraints (22.05 or later)."])

J("feature-partition-conflicts", "Reject features that do not exist in the partition", "features",
  """Check requested features against a table of which features each partition has and reject
  impossible pairs such as an a100 constraint in the CPU partition.""",
  """
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local have = name and PARTITION_FEATURES[name]
  if have == nil then return slurm.SUCCESS end
  for feature in want:gmatch("[%a_][%w_%-%.]*") do
    if not have[feature] then
      return reject_with(slurm.ESLURM_INVALID_FEATURE, "No node in partition %s has feature '%s'.", name, feature)
    end
  end
  """,
  cfg="""
  PARTITION_FEATURES = {
    batch = { icelake = true, skylake = true, ib = true },
    gpu   = { a100 = true, t4 = true, ib = true },
  }
  """,
  tests=[({"features": "a100"}, "ESLURM_INVALID_FEATURE"), ({"features": "a100", "partition": "gpu"}, "OK"),
         ({"features": "icelake&ib"}, "OK"), ({"features": "zzz", "partition": "long"}, "OK")])

J("translate-feature-aliases", "Translate old feature names to current ones", "features",
  """Rewrite retired feature names in --constraint to their replacements, so scripts written for
  the previous hardware generation keep working after a refresh.""",
  """
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  local rewritten = want:gsub("[%a_][%w_%-%.]*", function(name) return ALIASES[name] or name end)
  if rewritten ~= want then job_desc.features = rewritten end
  """,
  cfg='ALIASES = { broadwell = "skylake", k80 = "t4", opa = "ib" } -- old -> new',
  tests=[({"features": "broadwell&opa"}, "OK", {"features": "skylake&ib"}), ({"features": "icelake"}, "OK", {"features": "icelake"}), ({}, "OK")])

J("exclusive-for-wide-jobs", "Make wide jobs exclusive automatically", "features",
  """Set --exclusive on jobs at or above a node count. Large MPI runs suffer from noisy neighbors,
  and sharing their nodes saves almost nothing.""",
  """
  if node_count(job_desc) >= WIDE_NODES and job_desc.shared == slurm.NO_VAL16 then
    job_desc.shared = slurm.JOB_SHARED_NONE
  end
  """,
  cfg="WIDE_NODES = 8",
  tests=[({"min_nodes": 16}, "OK", {"shared": 0}), ({"min_nodes": 2}, "OK", {"shared": "@unset"}), ({"min_nodes": 16, "shared": 1}, "OK", {"shared": 1})])

J("block-exclusive-small-jobs", "Reject --exclusive on small jobs", "features",
  """Refuse --exclusive for jobs that ask for only a few CPUs. Taking a 64-core node to run a
  single-core job is the most common source of wasted capacity.""",
  """
  if job_desc.shared == slurm.JOB_SHARED_NONE and node_count(job_desc) == 1 and cpu_count(job_desc) < MIN_CPUS then
    return reject("--exclusive with %d CPU(s) would waste most of a node. Ask for at least %d CPUs or drop --exclusive.",
                  cpu_count(job_desc), MIN_CPUS)
  end
  """,
  cfg="MIN_CPUS = 32 -- about half a node",
  tests=[({"shared": 0}, "ERROR"), ({"shared": 0, "num_tasks": 48}, "OK"), ({"shared": 0, "min_nodes": 4}, "OK"), ({}, "OK")])

J("block-oversubscribe", "Reject --oversubscribe requests", "features",
  """Refuse --oversubscribe. Where partitions are configured with OverSubscribe=YES it lets a user
  place jobs on cores already allocated to others.""",
  """
  if job_desc.shared == slurm.JOB_SHARED_OK then
    return reject("--oversubscribe is not available on this cluster.")
  end
  """,
  tests=[({"shared": 1}, "ERROR"), ({"shared": 0}, "OK"), ({}, "OK")])

J("default-exclusive-user", "Share nodes only between one user's jobs", "features",
  """Set --exclusive=user on every job that did not choose a sharing mode, so a node runs jobs from
  one user at a time. A simple isolation measure for sensitive data.""",
  """
  if job_desc.shared == slurm.NO_VAL16 then
    job_desc.shared = slurm.JOB_SHARED_USER
  end
  """,
  tests=[({}, "OK", {"shared": 2}), ({"shared": 0}, "OK", {"shared": 0})],
  caveats=["Fragmentation goes up and throughput down. ExclusiveUser=YES on the partition does the same without a plugin."])

J("cap-nodelist-length", "Cap the size of --nodelist requests", "features",
  """Allow --nodelist but limit how many nodes it may name, so benchmark runs on a specific node
  remain possible while hand-built 200-node lists do not.""",
  """
  local list = job_desc.req_nodes
  if list == nil then return slurm.SUCCESS end
  local count = 0
  for item in list:gmatch("[^,]+") do
    local lo, hi = item:match("%[(%d+)%-(%d+)%]")
    if lo then count = count + tonumber(hi) - tonumber(lo) + 1 else count = count + 1 end
  end
  if count > MAX_NAMED then
    return reject("--nodelist may name at most %d nodes.", MAX_NAMED)
  end
  """,
  cfg="MAX_NAMED = 2",
  tests=[({"req_nodes": "node[001-050]"}, "ERROR"), ({"req_nodes": "node001,node002"}, "OK"), ({}, "OK")])

J("lowercase-constraints", "Lowercase feature names in --constraint", "features",
  """Convert --constraint to lower case. Feature matching is case sensitive, and users routinely
  type GPU model and CPU names in upper case.""",
  """
  local want = job_desc.features
  if want ~= nil and want ~= want:lower() then job_desc.features = want:lower() end
  """,
  tests=[({"features": "A100&IB"}, "OK", {"features": "a100&ib"}), ({"features": "ib"}, "OK", {"features": "ib"}), ({}, "OK")],
  caveats=["Only safe when every feature on the cluster is defined in lower case."])

# --------------------------------------------------- reservations, licenses
J("validate-reservation-exists", "Reject jobs naming a reservation that does not exist", "reservations-licenses",
  """Look the reservation name up in the controller's list and reject unknown names with the list
  of current ones. Catches stale --reservation lines left in scripts after a workshop.""",
  """
  local name = job_desc.reservation
  if name == nil then return slurm.SUCCESS end
  for one in name:gmatch("[^,]+") do
    if slurm.reservations[one] ~= nil then return slurm.SUCCESS end
  end
  local names = {}
  for n in pairs(slurm.reservations) do names[#names + 1] = n end
  table.sort(names)
  return reject_with(slurm.ESLURM_RESERVATION_INVALID, "Reservation '%s' does not exist. Current reservations: %s.",
                     name, #names > 0 and table.concat(names, ", ") or "none")
  """,
  tests=[({"reservation": "workshop"}, "ESLURM_RESERVATION_INVALID", None, {"resvs": {"maint": {"start_time": NOW}}}),
         ({"reservation": "workshop"}, "OK", None, {"resvs": {"workshop": {"start_time": NOW}}}), ({}, "OK")])

J("auto-join-user-reservation", "Put users into their reservation automatically", "reservations-licenses",
  """When a running reservation lists the submitting user and the job names none, attach the job to
  it. Course participants do not need to remember --reservation.""",
  """
  if job_desc.reservation ~= nil or job_desc.user_name == nil then return slurm.SUCCESS end
  local now = os.time()
  for name, resv in pairs(slurm.reservations) do
    if name:match(NAME_PATTERN) and resv.start_time <= now and resv.end_time > now and
       contains(split(resv.users or "", ","), job_desc.user_name) then
      job_desc.reservation = name
      note("Job placed in reservation %s.", name)
      return slurm.SUCCESS
    end
  end
  """,
  cfg='NAME_PATTERN = "^course" -- only reservations whose name matches are auto-joined',
  tests=[({"user_name": "alice"}, "OK", {"reservation": "course-mpi"}, {"resvs": {"course-mpi": {"start_time": NOW - 60, "end_time": NOW + 3600, "users": "bob,alice"}}}),
         ({"user_name": "carol"}, "OK", {"reservation": "@unset"}, {"resvs": {"course-mpi": {"start_time": NOW - 60, "end_time": NOW + 3600, "users": "bob,alice"}}}),
         ({"user_name": "alice"}, "OK", {"reservation": "@unset"}, {"resvs": {"course-mpi": {"start_time": NOW + 600, "end_time": NOW + 3600, "users": "alice"}}})],
  caveats=["Reservations granted by account rather than by user list are not matched."])

J("warn-job-outlasts-reservation", "Warn when a job is longer than its reservation", "reservations-licenses",
  """Tell the user when the job's time limit runs past the end of the reservation it names. Such a
  job never starts inside the reservation and the reason shown is not obvious.""",
  """
  local resv = job_desc.reservation and slurm.reservations[job_desc.reservation]
  local t = job_desc.time_limit
  if resv == nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  local start = math.max(os.time(), resv.start_time)
  local remaining = math.floor((resv.end_time - start) / 60)
  if t == slurm.INFINITE or t > remaining then
    note("Reservation %s has %d minutes left but this job asks for more. It will not start unless you lower --time.",
         job_desc.reservation, math.max(0, remaining))
  end
  """,
  tests=[({"reservation": "r1", "time_limit": 600}, "OK", None, {"msg": "60 minutes left", "resvs": {"r1": {"start_time": NOW - 10, "end_time": NOW + 3600}}}),
         ({"reservation": "r1", "time_limit": 30}, "OK", None, {"resvs": {"r1": {"start_time": NOW - 10, "end_time": NOW + 3600}}}), ({}, "OK")])

J("partition-from-reservation", "Set the partition from the reservation", "reservations-licenses",
  """When a job names a reservation but no partition, use the reservation's own partition. Saves
  users from the mismatch that leaves reservation jobs pending.""",
  """
  if job_desc.partition ~= nil or job_desc.reservation == nil then return slurm.SUCCESS end
  local resv = slurm.reservations[job_desc.reservation]
  if resv ~= nil and resv.partition ~= nil then job_desc.partition = resv.partition end
  """,
  tests=[({"reservation": "r1"}, "OK", {"partition": "gpu"}, {"resvs": {"r1": {"partition": "gpu"}}}),
         ({"reservation": "r1", "partition": "batch"}, "OK", {"partition": "batch"}, {"resvs": {"r1": {"partition": "gpu"}}}), ({}, "OK")])

J("warn-upcoming-maintenance", "Warn when a job overlaps a maintenance reservation", "reservations-licenses",
  """Compare the job's time limit with the start of the next maintenance reservation and tell the
  user when it cannot finish in time, along with the longest limit that would still fit.""",
  """
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or job_desc.reservation ~= nil then return slurm.SUCCESS end
  local now = os.time()
  for name, resv in pairs(slurm.reservations) do
    if name:lower():find(MAINT_WORD, 1, true) and resv.start_time > now then
      local fits = math.floor((resv.start_time - now) / 60)
      if t == slurm.INFINITE or t > fits then
        note("Maintenance (%s) starts %s. This job cannot finish before then and will wait until it is over. To run sooner, use --time=%d or less.",
             name, os.date("%Y-%m-%d %H:%M", resv.start_time), fits)
        return slurm.SUCCESS
      end
    end
  end
  """,
  cfg='MAINT_WORD = "maint" -- reservations whose name contains this are treated as maintenance',
  tests=[({"time_limit": 600}, "OK", None, {"msg": "--time=120 or less", "resvs": {"maint-jan": {"start_time": NOW + 7200, "end_time": NOW + 90000}}}),
         ({"time_limit": 60}, "OK", None, {"resvs": {"maint-jan": {"start_time": NOW + 7200, "end_time": NOW + 90000}}}), ({}, "OK")])

J("require-license-for-application", "Require a license request for licensed software", "reservations-licenses",
  """Reject batch scripts that run a licensed application without a matching --licenses request, so
  Slurm can hold the job until a seat is free instead of letting it fail at start.""",
  """
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local have = job_desc.licenses or ""
  for license, pattern in pairs(APPS) do
    if job_desc.script:match(pattern) and not have:find(license, 1, true) then
      return reject("This script runs %s. Add --licenses=%s:1 so the job waits for a free license.", license, license)
    end
  end
  """,
  cfg="""
  APPS = {                         -- license name -> Lua pattern that shows the application is used
    matlab = "%f[%w]matlab%f[%W]",
    ansys  = "%f[%w]fluent%f[%W]",
  }
  """,
  tests=[({"script": "#!/bin/bash\nmatlab -batch run\n"}, "ERROR"), ({"script": "#!/bin/bash\nmatlab -batch run\n", "licenses": "matlab:1"}, "OK"),
         ({"script": "#!/bin/bash\npython x.py\n"}, "OK"), ({}, "OK")])

J("validate-license-names", "Reject unknown license names", "reservations-licenses",
  """Check --licenses against the names configured on the cluster and list the valid ones on a
  mismatch. The stock error is a bare invalid license specification.""",
  """
  local want = job_desc.licenses
  if want == nil then return slurm.SUCCESS end
  for item in want:gmatch("[^,;|]+") do
    local name = item:match("^([^:@=]+)")
    if name and not KNOWN[name] then
      return reject_with(slurm.ESLURM_INVALID_LICENSES, "Unknown license '%s'. Available: %s.", name, KNOWN_NAMES)
    end
  end
  """,
  cfg="""
  KNOWN = { matlab = true, ansys = true, comsol = true }
  KNOWN_NAMES = "ansys, comsol, matlab"
  """,
  tests=[({"licenses": "matlb:1"}, "ESLURM_INVALID_LICENSES"), ({"licenses": "matlab:2,ansys"}, "OK"), ({}, "OK")])

J("cap-license-count", "Cap licenses requested per job", "reservations-licenses",
  """Limit how many seats of any one license a single job may take, so one submission cannot hold
  the site's whole pool.""",
  """
  local want = job_desc.licenses
  if want == nil then return slurm.SUCCESS end
  for item in want:gmatch("[^,;|]+") do
    local name, count = item:match("^([^:=]+)[:=](%d+)$")
    local cap = name and (CAPS[name] or DEFAULT_CAP)
    if cap and tonumber(count) > cap then
      return reject("%s %s licenses requested; a job may take at most %d.", count, name, cap)
    end
  end
  """,
  cfg="""
  CAPS = { ansys = 4 } -- license -> max per job
  DEFAULT_CAP = 2
  """,
  mod="same",
  tests=[({"licenses": "ansys:16"}, "ERROR"), ({"licenses": "ansys:4,matlab:1"}, "OK"), ({"licenses": "matlab:3"}, "ERROR"), ({}, "OK")])

J("add-filesystem-license", "Add a filesystem license to every job", "reservations-licenses",
  """Attach a pseudo-license for the scratch filesystem to every job. Setting that license count to
  zero then holds all new job starts during a storage outage without draining nodes.""",
  """
  local have = job_desc.licenses
  if have == nil then
    job_desc.licenses = FS_LICENSE .. ":1"
  elseif not have:find(FS_LICENSE, 1, true) then
    job_desc.licenses = have .. "," .. FS_LICENSE .. ":1"
  end
  """,
  cfg='FS_LICENSE = "scratch" -- define it in slurm.conf, e.g. Licenses=scratch:100000',
  tests=[({}, "OK", {"licenses": "scratch:1"}), ({"licenses": "matlab:1"}, "OK", {"licenses": "matlab:1,scratch:1"}), ({"licenses": "scratch:1"}, "OK", {"licenses": "scratch:1"})],
  caveats=["The license total must be larger than the number of jobs that can ever run at once."])

J("filesystem-license-from-workdir", "Add a filesystem license based on the work directory", "reservations-licenses",
  """Attach a pseudo-license for whichever filesystem the job runs from. During an outage of one
  filesystem, only the jobs that use it are held back.""",
  """
  local dir = job_desc.work_dir or ""
  for prefix, license in pairs(BY_PREFIX) do
    if dir:sub(1, #prefix) == prefix and not (job_desc.licenses or ""):find(license, 1, true) then
      if job_desc.licenses == nil then job_desc.licenses = license .. ":1"
      else job_desc.licenses = job_desc.licenses .. "," .. license .. ":1" end
    end
  end
  """,
  cfg='BY_PREFIX = { ["/scratch/"] = "fs_scratch", ["/projects/"] = "fs_projects" } -- path prefix -> license',
  tests=[({"work_dir": "/scratch/alice/r1"}, "OK", {"licenses": "fs_scratch:1"}), ({"work_dir": "/projects/p", "licenses": "matlab:1"}, "OK", {"licenses": "matlab:1,fs_projects:1"}),
         ({"work_dir": "/home/alice"}, "OK", {"licenses": "@unset"})],
  caveats=["Only sees the working directory. A job that cd's elsewhere or writes to another filesystem is not covered."])

J("block-reservation-for-batch-arrays", "Keep job arrays out of course reservations", "reservations-licenses",
  """Reject job arrays submitted into training reservations. One participant's thousand-task array
  would take the nodes set aside for the whole class.""",
  """
  local name = job_desc.reservation
  if name ~= nil and job_desc.array_inx ~= nil and name:match(NAME_PATTERN) then
    return reject("Job arrays are not allowed in reservation %s.", name)
  end
  """,
  cfg='NAME_PATTERN = "^course"',
  tests=[({"reservation": "course-mpi", "array_inx": "1-100"}, "ERROR"), ({"reservation": "course-mpi"}, "OK"), ({"reservation": "bench", "array_inx": "1-100"}, "OK")])

J("cap-job-size-in-reservation", "Cap job size inside shared reservations", "reservations-licenses",
  """Limit CPUs and time for jobs in reservations shared by a group, such as a workshop, so every
  participant gets a turn.""",
  """
  local name = job_desc.reservation
  if name == nil or not name:match(NAME_PATTERN) then return slurm.SUCCESS end
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("Jobs in reservation %s are limited to %d CPUs.", name, MAX_CPUS)
  end
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_MINUTES) then
    return reject("Jobs in reservation %s are limited to %d minutes.", name, MAX_MINUTES)
  end
  """,
  cfg="""
  NAME_PATTERN = "^course"
  MAX_CPUS = 8
  MAX_MINUTES = 30
  """,
  tests=[({"reservation": "course-a", "num_tasks": 64}, "ERROR"), ({"reservation": "course-a", "time_limit": 600}, "ERROR"),
         ({"reservation": "course-a", "num_tasks": 4, "time_limit": 20}, "OK"), ({"num_tasks": 64}, "OK")])
