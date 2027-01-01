# Server setup

Use an old Mac as a home server. Connect to it from your main computer.

**Status:** Draft. Steps are not tested unless marked "Tested".

## Terms

- **Server:** the old Mac.
- **Client:** the computer you work on.
- `<user>`: your account name on the server. Run `whoami` on the server to find it.
- `<server>`: the Tailscale name of the server.

## 1. Connect the two computers

1. Install [Tailscale](https://tailscale.com/download) on the server and the client.
2. Sign in to the same account on both.
3. On the client, test the connection:

   ```
   tailscale ping <server>
   ```

Result: the server replies with `pong`. **Tested.**

## 2. Turn on SSH

1. On the server, open System Settings > General > Sharing.
2. Turn on Remote Login.
3. Allow access for `<user>`.

Result: the server accepts SSH connections. **Tested.**

## 3. Log in with a key

Do these steps on the client.

1. If `~/.ssh/id_ed25519.pub` does not exist, create a key:

   ```
   ssh-keygen -t ed25519
   ```

2. Copy the key to the server. Enter the server password when asked:

   ```
   ssh-copy-id <user>@<server>
   ```

3. Test the login:

   ```
   ssh -o BatchMode=yes <user>@<server> hostname
   ```

Result: the server prints its name and does not ask for a password. **Tested.**

## 4. Keep the server awake

1. Connect the server to power.
2. On the server, turn off sleep:

   ```
   sudo pmset -a disablesleep 1
   ```

3. Check the setting:

   ```
   pmset -g | grep SleepDisabled
   ```

Result: `SleepDisabled 1`. **Tested.**

## 5. Install Docker

1. Install [OrbStack](https://orbstack.dev/download) on the server.
2. Open OrbStack and complete the setup.
3. On the server, test Docker:

   ```
   docker version
   ```

Result: Docker prints a Client section and a Server section. **Tested.**

## 6. Start Postgres and the daily backup

Do these steps on the server.

1. Clone this repository. See [Quick start](../README.md#quick-start).
2. Go to `infra/postgres`.
3. Run the setup script:

   ```
   bash setup.sh
   ```

The script creates a password in `.env`, starts Postgres and the daily backup, and tests a restore. It is safe to run again.

Result: the script prints `Setup complete.` **Tested on macOS and Ubuntu 24.04.**

**The script needs bash.** Mac and Linux have it. On Windows, use WSL or do these steps instead:

1. Copy `.env.example` to `.env`.
2. Add a password after `POSTGRES_PASSWORD=`. Use only letters and numbers.
3. Start the containers:

   ```
   docker compose up -d --wait
   ```

4. Wait one minute, then test a restore:

   ```
   docker compose exec backup bash /scripts/restore-test.sh
   ```

Result: the last command prints `Restore OK`.

## 7. Update the server

Do these steps on the server.

1. Go to the repository folder.
2. Get the new version and apply it:

   ```
   git pull
   bash infra/postgres/setup.sh
   ```

Result: the script prints `Setup complete.` **Tested on macOS.**

Docker restarts only the containers whose settings changed. If only a file in `scripts` changed, restart the backup container:

```
cd infra/postgres
docker compose restart backup
```

## 8. Connect to Postgres from the client

Postgres accepts connections only from the server itself. Tailscale can pass connections from your other devices to it.

1. On the server, share the port with your Tailscale devices:

   ```
   tailscale serve --bg --tcp 5432 tcp://localhost:5432
   ```

   If a Mac cannot find the `tailscale` command, use `/Applications/Tailscale.app/Contents/MacOS/Tailscale`.

2. On the client, test the port:

   ```
   nc -vz <server> 5432
   ```

3. In a database program, use host `<server>`, port `5432`, user `postgres`, and database `warehouse`. The password is in `infra/postgres/.env` on the server.

Result: the client can connect through Tailscale. Other computers on your home network cannot connect. The setting stays after Tailscale restarts. **Tested on macOS.**

To stop sharing the port:

```
tailscale serve --tcp=5432 off
```

## 9. Run Airflow

Do these steps on the server, in the top folder of the repository.

1. Start Airflow:

   ```
   bash airflow/setup.sh
   ```

   Result: the script prints `Airflow is ready`. **Tested on Ubuntu 24.04.**

2. Share the website with your Tailscale devices:

   ```
   tailscale serve --bg 8080
   ```

   Result: the command prints an address that works on your phone.

To apply a change later, run `git pull`. If packages or settings changed, run `bash airflow/setup.sh` again.

## To do

- Test that Postgres starts after a restart.
- Copy backups to a second computer.
