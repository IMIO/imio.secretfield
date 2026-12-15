# No encryption at rest in the first version

The first version stores the plain text of a secret in the ZODB. The pain to fix first is the leak paths: forms that send the stored value back to the browser, views, API responses, exports and logs. Encryption at rest protects against a different threat, a stolen database or backup, and it brings key management with it. It comes later, inside the `Secret` object (see ADR 0001), so adopters do not change.

## Consequences

- A copy of the database still exposes every secret. Treat `Data.fs` and its backups as sensitive, as before.
- Version history, where a content type uses it, keeps old secrets, and a revert restores the old one.
