# Updating the offline reference library

The worker starts with the Markdown notes in `knowledge/`. A signed pack can replace both collections. Updates are explicit. Never move customer files to the connected preparation machine.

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

The worker rebuilds embeddings transactionally if the pack, notes or model identities change. A successful rebuild clears old reviews so new answers use the current evidence. Drafts, private documents and answer history are retained. A failed rebuild rolls back. Restore the previous signed pair to roll back a release, or move both files out of this directory to use the built-in snapshot. There is no automatic downgrade protection, so verify version dates before installing.
