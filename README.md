# RFP Assist

A single-user, offline writing and review workspace for UK technology tenders. Paste the buyer’s question and your draft, attach the schedules and your approved evidence, and inspect Gemma’s proposed edits alongside references. The independent reviewer is optional and **off by default**.

See the [secure Mac startup and shutdown guide](SECURE-OPERATIONS.md) for first installation, offline checks, daily use and crash recovery.

## Get started on a Mac

Use an Apple Silicon Mac, a recent [Ollama](https://github.com/ollama/ollama/releases) CLI with Gemma 4 and EmbeddingGemma 2 support, [Colima](https://github.com/abiosoft/colima) with Docker and Compose v2 support, Python 3.10+ and Make. The launcher uses only the Python standard library. Allow room for model files, context, Colima and macOS. Start with the synthetic example to assess memory use and speed.

### 1. Prepare while connected

Use a trusted location outside iCloud, Dropbox and other synchronised folders. Keep private files outside this repository. Install and start Colima. If you already started these downloads, let them finish.

```sh
brew install colima docker docker-compose
colima start --runtime docker
docker compose version
```

```sh
ollama pull gemma4:26b
ollama pull embeddinggemma-2:740m
ollama list
```

Quit the regular Ollama menu-bar app after the downloads. The launcher uses its own instance of the same Ollama CLI and local model store. Leave Colima running.

```sh
git clone https://github.com/ehsankhfr/rfp-assist.git
cd rfp-assist
make prepare
make knowledge
```

`make prepare` fetches the pinned PostgreSQL image, builds the Python worker with hash-checked dependencies and records the two local model identities in `~/.rfp-assist/models.lock`. No project data or prompts are involved. Treat the first lock as trust on first use. Check the identities against your approved distribution. Re-run `make pin` only for a verified change. For an air gap, stage the code, models and images on a separate trusted computer and follow [the transfer procedure](SECURITY.md).

`make knowledge` downloads the 47 public HTML pages in [the source catalogue](scripts/sources.tsv), extracts plain text and signs a local snapshot alongside the 43 bundled notes. It uses Python and OpenSSH, never opens your database and does not send project content. Review the source list and applicable use terms first. Skip this step to use the bundled notes alone on a fresh install. See [offline updates](UPDATES.md) for refreshing or transferring the snapshot.

If you are upgrading an existing installation for DOC support, run `docker compose build worker` while online after updating the code. Your database and models are retained. Verify the rebuilt parser offline with `make test-imports`.

### 2. Disconnect before opening projects

Turn off Wi-Fi, unplug Ethernet and tethering, disconnect VPNs, and disable nearby sharing. Use a private, extension-free browser window with sync, online writing aids and translation disabled. Keep Colima running. On the Mac run

```sh
make check
make start
```

`make check` uses synthetic text to test embeddings and structured generation. It loads both models sequentially and reports Ollama's error details if a model request fails. `make start` refuses to start with detected external connectivity or changed model identities. Initial indexing may take a few minutes. Open the **complete session link printed in Terminal**. The port and token change on each start. Keep this link private.

Once the session link appears, run `make knowledge-status` in a second terminal in this directory. This reads actual public document, downloaded page, vector and dimension counts from PostgreSQL. With all 47 pages you should see 46 UK procurement and 44 engineering documents. Passage counts depend on source content. Check the **Knowledge library** for “Assessing Competitive Tenders” and open the page offline. Review an answer and inspect **Sources** to see which passages were selected. A URL is only a citation.

Run `make audit` while the workspace is open. It checks container interfaces and database TCP settings. Read [Security boundaries](SECURITY.md) before using confidential data. A software check cannot guarantee an air gap.

### 3. Respond to a tender

1. Choose **Try an example**, or **New RFP** and enter the buyer, dates, lot, constraints and scoring guidance in the brief.
2. In **Documents**, add tender files and official clarifications as **Tender document**. Only add approved case studies, certifications or references as **Approved company evidence**. For earlier bids, select **Previous RFP response**. All three types are private to this project. Read back the extracted text.
3. Use **Find questions** on a tender file or **Find in brief**. Check the wording against the original, select several questions, or edit one before adding it. You can also add a question manually. Include the published scoring bands, weighting, word cap and pass/fail criteria.
4. Write or paste your answer. Use **Save draft** or ⌘S. Reviewing or navigating within the app saves pending edits. Closing the tab with unsaved changes can lose text.
5. **Review response** checks your draft. An empty answer enables **Suggest a draft**. Check **Independent reviewer** for a second, blind buyer-side assessment using the same Gemma model, original draft and retrieved material. The second call gets no first-pass critique or suggested answer. It can repeat model errors. No additional model or online service is needed.
6. Inspect **Sources**, challenge unverified quotes and compare proposed wording. Keep your answer or accept the replacement. Use **History** to restore an older answer. Changes to the draft invalidate its review. Changing project evidence or the brief invalidates all its reviews.
7. **Export Word** downloads the current questions and answers without private evidence or AI comments. Save to a protected folder. Check limits in the actual submission template, review declarations, remove placeholders and get human approval. The app never submits a tender.

### 4. Shut down safely before reconnecting

Keep Wi-Fi, Ethernet, tethering and VPNs disconnected until shutdown is complete.

1. Select **Save draft** (or ⌘S), let any AI review or indexing finish, and keep exports in a protected local-only folder.
2. Close the entire private browser window.
3. In the Terminal running `make start`, press **Ctrl+C** once and wait for the shell prompt to return. The launcher shuts down its private Ollama server, Python worker and PostgreSQL database.
4. With Colima still running, open a Terminal in the repository directory and check the shutdown. If startup was interrupted or a container remains, run `make stop`.

   ```sh
   make stop
   docker ps --filter label=com.docker.compose.project=rfp-assist
   pgrep -fl 'scripts/start\.py'
   lsof -nP -iTCP:11537 -sTCP:LISTEN
   ```

   `docker ps` should succeed and list no running RFP Assist containers. There should be no RFP Assist launcher in the process list and no listener on TCP port 11537 (the private Ollama port). No output from `pgrep` or `lsof` is expected if nothing matches. If the launcher is still running, stop it from its original Terminal before retrying. If Docker is unavailable, a private process remains or a check is inconclusive, stay offline and investigate rather than assuming shutdown succeeded. `make stop` stops containers; it does not itself stop native Mac processes.

5. Optionally release Docker's resources if no other work uses Colima:

   ```sh
   colima stop
   ```

6. Reconnect only after verifying shutdown and checking that sensitive exports, source files and clipboard contents remain protected from cloud sync, sharing and backups. Follow your organisation's data-handling requirements; shutdown is not a guarantee of confidentiality or data erasure. See [Security boundaries](SECURITY.md).

**Your saved work is retained.** Normal shutdown preserves the `rfp-assist_records` database volume and downloaded Ollama models. Do not run `docker compose down -v`, remove the records volume or delete the Colima instance unless you intentionally want to delete stored data.

### 5. Restart for the next offline session

Disconnect the Mac again, ensure the regular Ollama menu-bar app is closed, and run these commands from the repository directory (start Colima only if it is stopped):

```sh
colima start --runtime docker
make start
```

Open the new complete session link printed in Terminal. Your saved projects should be available; the old session link will not work.

## Chat while writing

After updating an existing checkout, rebuild the worker with `docker compose build worker` before disconnecting. The chat table is created automatically on startup.

Open **Response → Chat** next to Draft review. Ask Gemma about the current question, for example “Which criteria have I missed?” or “Rewrite my response in 200 words and flag missing evidence.” Enter sends a message and Shift+Enter adds a line. Sending saves pending draft edits. Use **Compare wording** to inspect a proposed replacement and accept it or keep the current draft.

Each message uses the current brief, question, rubric, draft, relevant passages and optional previous response examples. Expand the references to inspect the passages Gemma cited. Check whether they support its conclusions. Chat runs separately from the optional independent review and stays out of Word exports.

The local database keeps up to 20 exchanges per question. Up to six recent exchanges are included in the next prompt when space permits. Turning off examples excludes earlier example-assisted exchanges from follow-up context. **Clear chat** deletes the saved conversation for this question. Editing a question clears its chat. Changing project-wide documents or the brief clears all chats for that project. Rebuilding the knowledge index clears saved chats across projects.

## Import client and supporting folders

After updating an existing checkout, rebuild the worker with `docker compose build worker` during preparation. The next offline startup adds question links to the database. Existing documents remain project-wide.

In **Response**, select the question first. Choose **Client folder** for buyer requirements and clarifications or **Supporting folder** for approved company evidence. For a mixed folder, import each category separately and deselect unrelated files. Review the preview, including subfolders, then choose **Import selected files**. The same formats and 12 MiB per-file limit apply as for single uploads. Review any failed files and check extracted text under **View question files**.

Only this question’s chat, review and optional independent review can retrieve these passages. Selection depends on relevance and passage limits. Adding or removing a question file clears that question’s chat and review. Deleting the question also removes its attachments. Files remain visible in **Documents** with their question number.

For material shared across questions, use the same folder buttons in **Documents**. This clears project-wide reviews and chats. Use **Find questions** on project-wide client files to extract new questions.

## Use previous responses as examples

For a folder, choose **Documents → Import examples folder**. Select a local folder, check the preview and deselect any files you do not want. Choose **Import selected examples**. Subfolders are included. Each selected file is indexed separately as a previous response in the current project. Subfolder names appear in source titles, so redact sensitive names too. Existing example titles start unchecked. Check the results for failures. Successful imports remain saved and clear project reviews and chats. This is a one-time import with no folder monitoring.

For one response, choose **Documents → Add document → Previous RFP response**. Upload a DOC, DOCX, searchable PDF, UTF-8 TXT, XLSX or Markdown file, or paste the text. Only import material you have permission to reuse and remove customer identifiers, sensitive terms and pricing first.

**Use previous RFP responses** appears in Draft review when the project has examples. It defaults on. Uncheck it to run without examples. For both new drafts and reviews, the coach can see up to three relevant passages from distinct example files, subject to available context. Inspect the passages actually supplied under **Sources**. The independent reviewer gets the original answer and normal sources only.

The coach is instructed to learn tone, structure and level of detail. Past responses cannot be cited as evidence or used for automatic tender question extraction. Supply verified claims separately as approved evidence. Check generated text for copied details or unsupported commitments before accepting it. Removing an example clears cached reviews but does not rewrite saved answers or history.

## Design

```text
Private browser  ── 127.0.0.1 + session token ──  Python launcher on Mac
                                                        │
                          ┌─────────────────────────────┴─────────────────────┐
                  127.0.0.1:11537                                Docker stdin/stdout
                  Native Ollama                                   Python worker
                  gemma4:26b                                      network_mode: none
                  embeddinggemma-2:740m                                 │
                                                         Unix socket in named volume
                                                                        │
                                                               PostgreSQL + pgvector
                                                               network_mode: none
```

Ollama stays on the Mac so you can use native acceleration and the models already downloaded. The UI is bundled HTML, CSS and JavaScript. There is no CDN, JavaScript package installation or runtime model pull. The worker communicates through JSON messages over the Docker CLI. Only the launcher translates model requests to fixed local Ollama endpoints.

The worker indexes 1,400-character passages with 150-character overlap, in batches of eight. It combines cosine distance and PostgreSQL English full-text ranking using reciprocal rank fusion. A review retrieves up to five tender passages, two evidence passages and three notes from each public collection. The question, rubric, draft and brief always go directly to the model. Retrieval is project-filtered before ranking. Quotes are checked for literal presence in the cited passage. A match alone does not prove that the conclusion follows.

## Knowledge and updates

The bundled snapshot contains 21 [UK procurement](knowledge/uk-procurement.md) and 22 [engineering](knowledge/engineering.md) notes. These are original summaries and practical bid-writing advice with source links and check dates. The source links are displayed as text and never fetched during review. The library is selective. Check the buyer's instructions, clarifications, current law and applicable policies for each procurement. See [offline updates](UPDATES.md) to prepare and import signed replacements without enabling network access.

## Limits and tests

- One trusted local operator. Each project has a private evidence collection. There is no shared cross-buyer evidence search.
- Accepts searchable PDF, binary Word DOC (Word 97–2003), DOCX, XLSX, UTF-8 TXT and Markdown. Limit 12 MiB and 300,000 extracted characters per upload. Legacy DOC text is extracted with Antiword inside the offline worker. Convert encrypted documents or RTF files labelled .doc to unprotected DOCX first. Scans require separate local OCR. Word headers, text boxes, tracked changes, visual layout, images and spreadsheet calculations may be missing. Use cached spreadsheet values and check visible sheets. Paste important exclusions or tables explicitly.
- The launcher requests a 24,576-token context and caps generation at 4,096 tokens. Review long answers in sections. Extracted questions and estimated scores are aids to human review. Word counting uses whitespace.
- `make test` runs standard-library launcher tests. `make integration` uses the prepared images, an isolated temporary Compose project, real pgvector and deterministic model responses. It removes its own temporary volumes afterwards. `make check` is the separate real-model smoke test.
- If `make check` reports `structured output is unavailable` and both Homebrew Ollama and Ollama.app are installed, select the app's CLI in the same terminal before running `make check` and `make start`: `export PATH="/Applications/Ollama.app/Contents/Resources:$PATH"`. Some Homebrew installations lack the MLX structured-output library. The launcher uses the first `ollama` on `PATH`.
- If setup fails, check `docker compose version`, `ollama --version`, the model names, available memory and the user running Docker. If the network guard blocks startup, inspect `/sbin/ifconfig -a` for active interfaces and virtual adapters. Use a disconnected machine if necessary. Never share logs containing the session URL or bid material.
