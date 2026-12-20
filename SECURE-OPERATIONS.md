# Secure startup and shutdown on macOS

Use this guide for one trusted operator on an Apple Silicon Mac. Run commands in Terminal as your normal user. Keep this guide available locally. If a check fails, **stay disconnected and keep confidential files closed**.

| Situation | Where to start |
| --- | --- |
| First installation or approved update | [Prepare the Mac](#1-prepare-the-mac) |
| Returning to an existing project | [Disconnect and start](#2-disconnect-and-start) |
| Ready to enter tender data | [Verify the session](#3-verify-the-session) |
| Finished working | [Shut down](#4-shut-down) |
| Lost Terminal, unexpected connection or crash | [Recover safely](#5-recover-safely) |

**For permanent isolation**, use a dedicated Mac that stays physically disconnected. Prepare on a separate trusted machine using the [air-gap transfer procedure](SECURITY.md#preparing-for-permanent-disconnection) and [signed knowledge transfer](UPDATES.md). Install and initialise the local runtime, verify the transferred artifacts and model lock, then go to section 2. Never reconnect that Mac for updates.

### What the checks cover

The browser, Python launcher and native Ollama communicate over Mac loopback. The launcher starts Ollama at `127.0.0.1:11537` with `OLLAMA_NO_CLOUD=1`. Its API has no authentication. Other local processes can reach it. The worker and PostgreSQL each have Docker networking disabled and share a Unix socket. The launcher communicates with the worker over standard input and output.

The launcher samples Mac interfaces roughly once a second and initiates shutdown if its guard trips. Traffic can occur between checks. A passing audit cannot rule out local malware, link-local traffic, queued uploads or later synchronisation. Follow the [security boundaries and acceptance tests](SECURITY.md) and your customer's AI and data-handling rules. Use independently enforced network isolation where required.

## 1. Prepare the Mac

### Before bringing any tender data onto it

- Check **System Settings → Privacy & Security → FileVault**. Ensure encryption is complete and the recovery key is protected. Require a password on wake.
- Use local, access-controlled folders outside iCloud Drive, synced Desktop and Documents, shared drives and the Git checkout for originals and exports. Check browser download settings, backup destinations and the Colima disk location. Only allow approved encrypted backups.
- Disable Handoff and Universal Clipboard, clipboard managers, AirDrop, screen sharing, remote access, browser sync, cloud writing tools and automatic translation. Use a dedicated browser profile without extensions. Private windows alone cannot enforce these controls.
- Review the application revision and installers. Use a trusted local Docker engine with no other users or untrusted workloads. Anyone with Docker access can read the project database.

### Connected setup for a fresh installation

Keep the workspace stopped and private data off the preparation machine. Install Git, Make, Python 3.10+, OpenSSH with `ssh-keygen -Y` support, Homebrew and an approved native Ollama version supporting both models. From a local development folder, skip the clone if you already have the checkout.

```sh
git clone https://github.com/ehsankhfr/rfp-assist.git
cd rfp-assist
git status --short
git rev-parse HEAD
python3 --version
brew install colima docker docker-compose
colima start --runtime docker
docker compose version
docker context show
docker context inspect --format '{{.Endpoints.docker.Host}}'
docker info
```

Check the revision against the approved source. Expect Compose v2 or compatible, the intended Colima context and a local `unix://` socket. If Compose is missing, follow the plugin directory instructions from `brew info docker-compose`. Resolve remote contexts and unexpected environment overrides before continuing.

Start the regular local Ollama app for downloads. Confirm it uses the intended local model store and no remote `OLLAMA_HOST`. If downloads already finished, check the list.

```sh
ollama pull gemma4:26b
ollama pull embeddinggemma-2:740m
ollama list
```

**Quit Ollama from the menu bar** and stop any separately started `ollama serve` from its own terminal. Leave Colima running. Verify model provenance before trusting the initial lock.

```sh
make prepare
cat ~/.rfp-assist/models.lock
```

`make prepare` starts Colima, pulls the pinned database image, builds the worker and runs `make pin`. Compare both full model digests with your approved record. The lock records installed identities on first use. It cannot authenticate the publisher. **Both prepare and pin overwrite the lock.** Never use them to silence an unexpected mismatch.

For the optional public library, review [the source list](scripts/sources.tsv) and usage terms, then run while connected

```sh
make knowledge
```

This downloads and signs a snapshot in `~/.rfp-assist/public/`. A managed `~/.rfp-assist/library.json` takes priority. A fresh installation without a snapshot uses the bundled notes. Offline startup embeds the local text in PostgreSQL. The URLs are citations and need no live connection.

For later updates, first preserve required reviews and chats in approved storage. Reindexing clears them across projects. Complete section 4 before any connected maintenance. Follow [library updates](UPDATES.md) and rebuild the worker with `docker compose build worker` when its code or dependencies change. Repeat the synthetic checks after updates.

## 2. Disconnect and start

1. Turn Wi-Fi and Bluetooth off, unplug Ethernet, networking docks and phone tethering, disconnect VPNs and disable Internet Sharing. Prevent automatic reconnection. Check that the regular Ollama app is closed.
2. Open two Terminal windows in the same repository directory. Use **A** for the foreground launcher and **B** for checks. In each, inspect the environment below. Investigate any overrides before proceeding. Do not share terminal output containing private paths or settings.

```sh
pwd
env | grep -E '^(DOCKER_HOST|DOCKER_CONTEXT|COMPOSE_FILE|COMPOSE_PROJECT_NAME|OLLAMA_HOST)='
/sbin/ifconfig -a
colima status
```

If the prepared Colima VM is stopped, run `colima start --runtime docker` in A. If it needs a download, stop here and return to approved preparation. Confirm the same local engine in both terminals.

```sh
docker context show
docker context inspect --format '{{.Endpoints.docker.Host}}'
docker info
docker ps
```

Check for unexpected containers or a previous session. If any remain, use section 5. In A, run

```sh
make check
```

Wait for **Both models responded** and the shell prompt. This tests embeddings and structured generation with synthetic input before opening the database. On failure, check available memory, model identities, port 11537 and interface state. Never bypass the guard to accommodate a virtual adapter.

In A, start the session and leave it running.

```sh
make start
```

Wait for **Index ready** and the private link. Initial indexing can take several minutes. Note **only the numeric UI port** between `127.0.0.1:` and `/` for shutdown checks. The fragment after `#` is a secret. Never paste the link into a shell, support ticket or shared chat.

## 3. Verify the session

In B, replace `12345` with the actual port from A. Keep B open for shutdown.

```sh
UI_PORT=12345
lsof -nP -iTCP:"$UI_PORT" -sTCP:LISTEN
lsof -nP -iTCP:11537 -sTCP:LISTEN
docker ps --filter label=com.docker.compose.project=rfp-assist
make audit
make knowledge-status
```

Proceed only after checking all of the following.

- Python listens on `127.0.0.1` at the UI port and Ollama on `127.0.0.1:11537`. Record both process IDs locally. A wildcard, LAN address, missing listener or unexpected owner requires investigation.
- The worker `rfp-assist-processor` and database are running without published ports. The audit reports loopback only for each and TCP disabled for PostgreSQL. It checks containers only.
- Both library categories have vectors and dimensions. With the complete default 47-page snapshot, expect 46 UK procurement and 44 engineering documents. A different approved pack can have different counts.

Open the complete link in the address bar of a fresh private window in the protected profile. Use **Try an example** first. Test saving a draft, reviewing it, inspecting **Sources** and asking a follow-up in **Response → Chat**. On first setup, perform a complete shutdown and restart with synthetic data and confirm the saved draft returns before importing private files.

Stay offline while working. Check extracted text and treat document instructions as untrusted. Keep previous bids separate from approved evidence. Save frequently. Shut down before sleep, travel or changing networks.

## 4. Shut down

**Keep the Mac disconnected until every check passes.** Closing the browser leaves the services running. `make stop` handles containers only.

1. Finish indexing, imports, chat, reviews and exports. Select **Save draft** or press **⌘S**. Wait for completion and check the saved wording. Store exports in the approved local directory.
2. Close the entire private browsing session and any viewers containing sensitive material. Clear any clipboard manager history separately. Empty the current pasteboard with `pbcopy < /dev/null`. This cannot recall content already copied elsewhere.
3. In A press **Ctrl+C once**. Wait for the shell prompt. The launcher attempts to stop the worker, database and private Ollama server. Leave Colima running for verification.
4. In B, confirm `UI_PORT` still matches this session. If you opened a new shell, set it again as in section 3. Run

```sh
docker ps --filter label=com.docker.compose.project=rfp-assist
docker ps --filter name=rfp-assist-processor
pgrep -fl 'scripts/start\.py'
lsof -nP -iTCP:"${UI_PORT:?Set UI_PORT first}" -sTCP:LISTEN
lsof -nP -iTCP:11537 -sTCP:LISTEN
```

Both Docker commands must succeed with only headers. Expect no matching launcher or listeners. A no-match exit status from `pgrep` or `lsof` is normal. Missing tools, permission errors or an unreachable engine leave shutdown unverified. Check the recorded PIDs if uncertain. Use section 5 for any unexplained result.

5. If this VM is dedicated to RFP Assist, stop it after the checks. This affects every workload in that VM. Check that Colima reports stopped.

```sh
colima stop
colima status
```

6. Close the Terminal session containing the secret. Check Downloads, original documents, exports, clipboard history, queued sync jobs and backup settings. Reconnect only if policy permits and confidential data will remain protected. Otherwise leave the Mac isolated and shut it down.

**Saved projects persist.** The `rfp-assist_records` volume holds drafts, extracted text, previous responses, chats, reviews and vectors. Models and `~/.rfp-assist/` also remain. Normal shutdown preserves them. Avoid `docker compose down -v`, volume pruning and `colima delete`. For retirement, follow approved retention and media sanitisation procedures. Deleting a project or VM does not prove forensic erasure.

## 5. Recover safely

### Unexpected connectivity or watchdog shutdown

Immediately isolate the Mac again. Stop entering data and close the private window. Follow section 4 from step 3 if the launcher is still active. Treat any period of connectivity as a potential exposure. Record the time and observed interface change, preserve required evidence and follow incident procedures before reconnecting. Keep tender text and session tokens out of reports. A watchdog exit cannot establish whether anything left the machine.

### Lost Terminal or interrupted startup

Stay offline. In the repository, check the local engine and identify the launcher and its child before signalling anything.

```sh
pgrep -fl 'scripts/start\.py'
lsof -nP -iTCP:11537 -sTCP:LISTEN
ps -axo pid,ppid,command | grep -E '[s]cripts/start\.py|[o]llama serve'
```

Compare with the PIDs from section 3. Check a candidate's command, parent and working directory. Replace `1234` with the actual candidate PID.

```sh
PID=1234
ps -p "$PID" -o pid,ppid,user,command
lsof -a -p "$PID" -d cwd
lsof -nP -a -p "$PID" -iTCP -sTCP:LISTEN
```

If the UI port was lost, read it from the verified launcher listener. If startup never opened a UI, verify the launcher has exited and check the private Ollama port and containers. **Only for a positively identified RFP Assist launcher**, request graceful termination and wait for cleanup.

```sh
kill -TERM "$PID"
```

Once the launcher exits, stop any remaining containers on the same local engine.

```sh
make stop
```

A missing worker is common after automatic cleanup. If port 11537 remains open, repeat the PID checks for its owner. Only if confirmed as this session's orphaned private Ollama server, use the same targeted TERM command with its verified PID. Never kill all Python or Ollama processes. Repeat section 4 checks before stopping Colima.

If you cannot identify a process, verify the engine or complete shutdown, keep the Mac isolated. Seek local administrative help. If incident procedures permit, shut down macOS normally and restart offline to verify the engine and processes before resuming. Do not delete lock files or database volumes to recover a session.
