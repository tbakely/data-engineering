# CI/CD

How to test each change automatically before it reaches the main branch.

Example file: [test-setup.yml](../.github/workflows/test-setup.yml).

## Terms

| Term | Meaning |
| --- | --- |
| Continuous integration (CI) | Test each change automatically |
| Continuous delivery or deployment (CD) | Release each tested change automatically. With delivery, a person approves the release. |
| Pull request (PR) | A request to merge a branch into `main` |
| Workflow | A file that tells GitHub what to run and when |
| Runner | The computer that runs the workflow |

This repository uses CI only. We update the server by hand, because one server does not need automatic releases.

## Why use CI

- **It tests on a clean computer.** It finds steps that work only because of something already installed on yours.
- **It runs every time.** It does not depend on memory.
- **It finds problems before the merge.** A problem is easier to fix while the change is small.
- **It proves the guide works.** The test uses the same script that a new user runs.

## How it works here

1. You open a PR or push to its branch.
2. GitHub starts a new Linux VM.
3. The VM clones the repository and runs `setup.sh`, which tests a restore.
4. The VM runs `setup.sh` again and checks that the password did not change.
5. The PR shows pass or fail. GitHub deletes the VM.

If a command returns an exit code other than 0, the step fails. This is why scripts must stop on errors.

## What it does not test

- macOS steps, such as sleep settings and Tailscale
- Windows
- your real data

A pass means "the tested steps work". It does not mean "nothing is wrong".

## Where this helps at work

- **dbt:** build and test the changed models on each PR.
- **Pipelines:** run the code on a small sample before it uses real data.
- **Fabric and Snowflake:** test changes in a development workspace or database, then release the same code to production.
