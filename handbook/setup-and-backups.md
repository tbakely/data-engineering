# Setup scripts and backups

Why to script a setup, why to back up a database, and what makes each one reliable.

Example files: [infra/postgres](../infra/postgres).

## Why use a setup script

A setup script is a record of how a system was built.

- **You can rebuild.** If the server fails, run the script on a new one.
- **You get the same result each time.** Manual steps are easy to skip or change.
- **Others can review it.** A script in git shows what changed, when, and who changed it.

Tools such as Terraform apply the same idea to cloud platforms.

## What makes a setup script reliable

| Practice | Why it helps | In `setup.sh` |
| --- | --- | --- |
| Stop on the first error | Later steps do not run on a broken setup | `set -euo pipefail` |
| Check requirements first | You find problems before anything changes | Checks Docker and looks for an existing database |
| Make it safe to run again | You can fix a problem and run it again | Keeps `.env` if it exists |
| Keep secrets out of code | Passwords do not get into git | Writes the password to `.env` |
| Test the result | "It ran" does not mean "it works" | Restores a backup |
| Test on a clean computer | You find problems that your own computer hides | Tested in a new Ubuntu VM |

A script that is safe to run again is called **idempotent**. The same rule applies to pipelines: a second run must not create duplicate data.

## Why back up

A Docker volume keeps data when a container is deleted. It does not protect you from:

- a failed disk
- a wrong `DROP` or `DELETE`
- a deleted volume

A backup lets you go back to an earlier copy.

## What makes a backup reliable

| Practice | Why it helps | In our files |
| --- | --- | --- |
| Schedule it | It does not depend on memory | The `backup` container runs it every 24 hours |
| Write to a temporary file, then rename it | A failed run does not replace a good backup | `backup.sh` writes `.partial` first |
| Check the file | You find an unreadable file early | `pg_restore --list` |
| Test a restore | It proves you can get the data back | `setup.sh` does this each time it runs |
| Keep more than one | You may find a problem days later | Keeps the newest 7 |
| Keep a copy on another computer | One failed disk does not delete everything | **Not done** |
| Send an alert on failure | You know when backups stop | **Not done** |

## Two questions to ask about any backup

- **How much data can we lose?** This is the recovery point objective (RPO). With daily backups, it is about 24 hours.
- **How long can a restore take?** This is the recovery time objective (RTO). Time a real restore to see if you can meet it.

The answers set the backup schedule and the cost.

## Where this helps at work

- **Design reviews:** ask for the RPO, the RTO, and the date of the last restore test.
- **Pipelines:** use the same practices. Stop on errors, make runs idempotent, and check the output.
- **Managed platforms:** find out what the platform recovers, for how long, and what you must do yourself.
