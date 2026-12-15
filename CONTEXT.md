# imio.secretfield

A Plone add-on for credentials that a site must send to external services. It keeps such a value out of every place a person or a client can read it, on content and in the registry.

## Language

**Secret**:
A credential that the site sends to an external service, held as an opaque value that shows a mask wherever it is printed. A Secret always holds a value.
_Avoid_: Password (that is one kind of Secret), token, key, credential

**No secret**:
The state of a secret field that holds nothing. It is not an empty Secret.
_Avoid_: Empty secret, blank secret

**Secret field**:
A field on a content type or a registry record that holds a Secret or no secret.
_Avoid_: Password field

**Reveal**:
To get the plain text of a Secret. Code reveals on purpose. Nothing else reveals, unless the schema of a secret field puts the field in the REST API.
_Avoid_: Decrypt, read, get value

**Mask**:
The fixed text shown in place of a Secret. It says nothing about the value, not even its length.
_Avoid_: Placeholder, stars

**Hint**:
The last few characters of a Secret, shown so that a person can tell two values apart. A secret field shows no hint unless its schema asks for one.
_Avoid_: Preview, suffix, partial value

**Status**:
What a person may learn about a secret field: a value is stored, or no value is stored, plus the hint when the field asks for one.

**Keep**:
To leave a stored Secret untouched. A blank input means keep.

**Replace**:
To store a new Secret in place of the stored one.
_Avoid_: Update, change

**Delete**:
To go from a stored Secret to no secret. A person asks for it explicitly; a blank input never deletes.
_Avoid_: Clear, reset, empty

**Leak path**:
A place where the plain text of a Secret could reach a person or a client: a form, a view, an API response, an export, a diff, a search index, a log.

**Adopter**:
A package that declares a secret field in its own schema.
_Avoid_: Consumer, client
