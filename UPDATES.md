# Updating the offline reference library

The worker starts with the Markdown notes in `knowledge/`. A signed pack can replace both collections. Updates are explicit. Never move customer files to the connected preparation machine.

## Download public pages

Stop the workspace before connecting. On a trusted preparation machine run `make knowledge`. The only inputs are the public catalogue and bundled notes. This reads exactly the catalogued HTML pages, including selected detailed guidance and chapters. It does not crawl arbitrary links or extract attached PDFs. Some pages are indexes. Check for missing context or navigation text. Observe the publishers’ licensing and reuse terms.

A failed download leaves the previous snapshot unchanged. Review the failed entry, check network access and retry. The snapshot is in `~/.rfp-assist/public/`. The manifest lists fetched URLs and original HTML checksums. The timestamp on a downloaded page is the UTC fetch date. The automatic local signature uses an unencrypted key in the same user-only directory. It detects corruption but cannot protect against an attacker with write access to that account. It does not certify publisher identity or content accuracy. Inspect text before relying on it.

After disconnecting, run `make start`. The launcher verifies the snapshot, then the network-disabled worker splits the text, requests local embeddings in batches, and stores text and vectors in PostgreSQL. Allow time for about a thousand passages. The first run and any changes to the dated snapshot trigger reindexing and clear previous assessments. Save any feedback you need before updating. An unchanged snapshot is reused. No scheduled downloads occur. Move the entire public folder out of the state directory to revert to the bundled notes.

An organisation-managed `~/.rfp-assist/library.json` always takes priority over the automatic pack. For a separate permanently offline Mac, sign the generated `public/library.json` with your trusted organisational key in a fresh staging directory and use the transfer procedure below. Never transfer the automatic private key.

## Prepare and sign

On a separate connected system review the primary sources. Check effective dates, jurisdictions, transitional rules and superseded policy. Record the actual date checked in the first line of each file. Use the existing format with one section per note, an HTTPS source on its own line and original text underneath. Create separate files if the review dates differ. Keep both collection names unchanged. Review the diff for private information, source quality and licensing rights.

Use OpenSSH 8.2+ with a dedicated trusted signing key. Prepare a full snapshot in a fresh folder.

```sh
python3 scripts/pack.py > library.json
ssh-keygen -Y sign -f /path/to/signing-key -n rfp-assist library.json
```

Transfer just `library.json` and `library.json.sig`. Establish trust in the signing public key separately. Keep private keys off the inference machine. Signing establishes provenance, not correctness or freshness.

## Apply on the offline Mac

Stop the application. Set up `~/.rfp-assist/allowed_signers` once, using a trusted key verified independently. Each allowed key occupies a line of this form.

```text
rfp-library ssh-ed25519 PUBLIC_KEY_BASE64
```

Keep a backup of any previous signed pair. Verify the dates and expected release, then copy both files to `~/.rfp-assist/`. A pack is limited to 5 MiB. Start the workspace. If `library.json` exists, the launcher verifies the exact bytes against the local allowlist before handing them to the offline worker. Invalid signatures stop startup. Check the library titles and dates after import.

The worker rebuilds embeddings transactionally if the pack, notes or model identities change. A successful rebuild clears old reviews so new answers use the current evidence. Drafts, private documents and answer history are retained. A failed rebuild rolls back. Restore the previous signed pair to roll back a release, or move both files out of this directory to fall back to the local public pack if present, otherwise the built-in snapshot. There is no automatic downgrade protection, so verify version dates before installing.
