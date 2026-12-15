# A secret is an opaque value object, not a str

A secret field stores a `Secret` object. Its `str()` and `repr()` give the mask, and code gets the plain text only through an explicit `reveal()`. We chose this over a plain `str` with a read helper because the mask then protects every place that prints a value without knowing about secrets (the registry listing, diff views, audit logs, tracebacks), and because encryption at rest can be added later inside the object without a change in adopter code.

## Considered Options

- **Plain `str`, read directly.** No new API, but every unaware code path leaks, and encryption later changes every read site.
- **Plain `str` plus one read helper.** Keeps registry storage standard and gives the seam for encryption, but protects no code path that prints the stored value.

## Consequences

- plone.registry only accepts its own field classes, so the add-on registers its own persistent field for registry records.
- Every read site in an adopter changes from the bare attribute to `reveal()`, and existing values need an upgrade step. The add-on ships helpers for that conversion.
- `Secret` compares by value with another `Secret` and never equals a `str`. A field with nothing stored holds `None`, never an empty `Secret`.
- `Secret` must not be callable: page templates and the diff tool call any callable value they meet.
