# Security boundaries

Use this workspace on a trusted, single-user machine. Read your customer's rules about AI, classified material, personal data and disclosure first. Model origin and an offline toggle do not establish confidentiality.

Follow the [secure startup and shutdown guide](SECURE-OPERATIONS.md) for operational checks and incident recovery.

## What runs where

- Both containers use `network_mode: none` and publish no ports. PostgreSQL also has TCP disabled. The worker is non-root, capability-free and read-only apart from temporary memory. The private socket volume is read-only on the worker. The database only accepts a local peer-authenticated administrator and a limited writer over its socket after initialisation. Access to Docker or the socket volume implies access to customer data.
- The Mac launcher serves four static resources and checks Host, Origin, JSON content type and a random per-session token on data requests. There is no CORS allowance. The browser receives source text, never active markup from the model. The session secret goes in the URL fragment and tab-scoped session storage. The private Ollama server is loopback-only with cloud features disabled. Its API itself is unauthenticated. Trust all users and processes on this Mac.
- During use the launcher checks installed model digests and only requests model listing, embedding and chat at a fixed loopback endpoint. It gives Gemma no tools or URL fetcher. It ignores HTTP proxy settings. The lock records installed manifest identities. It does not authenticate upstream publishers or rehash every local model file.
- On macOS the host guard checks interface configuration before opening data, between worker exchanges and approximately once a second. An unexpected interface state stops inference and initiates shutdown. Linux hosts must have only loopback. This is a detection mechanism. A change can occur between polls. Link-local communication, other system services, queued transfers, host compromise, malicious local processes, browser extensions and backups are outside its guarantees. Use a dedicated physically disconnected Mac for high assurance. Apply an independently managed outbound deny policy where required. Never treat this app as an accredited enclave.
- The browser and native Ollama run outside Docker. The system uses local TCP. No runtime internet access is required. Keep the host disconnected throughout processing and close the private window before reconnecting. A connected Mac is unsupported by the default launcher.

## Data handling

Use FileVault, local-only storage and a protected browser profile. Disable cloud sync, Universal Clipboard and sharing. Project content, prior answers, chat messages and their referenced passages, source text, vectors and review snapshots live in the `rfp-assist_records` volume inside Docker. The original uploaded file bytes are processed in memory. Application request logging is suppressed and Docker logging is disabled. Protect swap, system diagnostics and Docker storage as sensitive. Deleting a project cascades through its data but is not forensic erasure. Word exports, backups, clipboard history and original files require separate handling. Never commit customer data. The Docker build context is restricted to application sources, reference notes and dependency locks.

## Preparing for permanent disconnection

On a trusted online staging Mac matching the destination architecture, complete `make prepare` before handling private data. Export both prepared images using `docker image save -o images.tar rfp-assist-worker:local pgvector/pgvector:pg17`. Check the pgvector image tag and digest first. If the digest-only pull has no local tag, pull `pgvector/pgvector:pg17` and compare its repository digest to `compose.yaml` before saving. Transfer the application revision, a clean Ollama store containing just the approved model manifests and blobs, trusted installers and images on approved media. Never copy Ollama identity keys or history. Verify the artifact hashes against a separately authenticated record.

On the disconnected Mac install the local requirements, load `docker image load -i images.tar`, restore the model store and verify local Docker recognises the exact pinned digest with `docker image inspect`. Some engine versions drop manifest-list metadata during transfers. In that case use an approved OCI transport preserving digests or stage the images directly on the Mac before isolation. Run `make pin` and compare against the approved model digests, then `make check` and `make start` without connecting to the network. The cross-machine transfer procedure requires validation on the target Docker and Ollama versions.

## Acceptance checks

1. Use only synthetic inputs. Verify a connected launch refuses to start, then disconnect and launch from a cold restart. Verify `make check` and `make audit`.
2. Verify the UI is listening only on 127.0.0.1 and both containers have only loopback. Confirm your operating system firewall and network monitoring independently. The audit only inspects containers.
3. Try the sample workflow, upload a document containing an external image reference as plain text and check the browser makes no remote request. Verify a second project cannot retrieve it.
4. Confirm startup refuses a missing model or a changed model lock. Check the application stops on a connectivity change in an isolated test environment with dummy data. Repeat after any software or policy change.
5. Keep all analysis subject to human review. The retrieval boundary reduces exposure but cannot make instructions in untrusted documents safe to follow automatically.
