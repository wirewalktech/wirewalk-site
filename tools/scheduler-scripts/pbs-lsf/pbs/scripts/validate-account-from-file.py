# validate-account-from-file.py - Check PBS account strings against a membership file
#
# A format check does not stop users charging work to someone else's account.
# This hook checks membership against a file exported from your allocation
# system, and fills in the account when the user has exactly one.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Text file: 'account: user1 user2 ...' per line, # for comments.
MEMBERSHIP_FILE = '/var/spool/pbs/site/account_members'
# Accept jobs when the file cannot be read (True) or reject them (False).
FAIL_OPEN = True
# ------------------------------------------------------------ END CONFIG


def _load():
    table = {}
    with open(MEMBERSHIP_FILE) as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if ":" in line:
                acct, users = line.split(":", 1)
                table[acct.strip()] = set(users.split())
    return table


def main(e):
    job = e.job
    try:
        table = _load()
    except (IOError, OSError):
        if FAIL_OPEN:
            pbs.logmsg(pbs.LOG_WARNING, "%s: cannot read %s" % (e.hook_name, MEMBERSHIP_FILE))
            e.accept()
        e.reject("Account membership data is unavailable; try again later.")
    user = e.requestor
    mine = sorted(a for a, users in table.items() if user in users)
    acct = str(job.Account_Name) if job.Account_Name else ""
    if acct:
        if acct not in mine:
            e.reject("You are not a member of account '%s'. Your accounts: %s"
                     % (acct, ", ".join(mine) or "none"))
        e.accept()
    if len(mine) == 1:
        job.Account_Name = mine[0]
        e.accept()
    if not mine:
        e.reject("You do not belong to any account; contact the administrators.")
    e.reject("You belong to several accounts (%s). Choose one with qsub -A."
             % ", ".join(mine))


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
