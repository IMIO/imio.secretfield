================
imio.secretfield
================

A secret field for Plone 6.2 sites (Classic UI).

A site often holds credentials that it sends to other services: the password
of a web service account, an API key, an OAuth client secret. With the stock
fields of Plone 6.2, such a value comes back to anyone who can open the form:

- the edit form writes the stored password into the HTML of the page;
- an editor who saves the form with an empty password field erases the
  stored password;
- the view of the content shows the password;
- the REST API returns it, for content and for registry records;
- an export of the registry writes it to ``registry.xml``.

``imio.secretfield`` gives one field, for content types and for registry
records, that closes these leak paths. It does not encrypt the database: see
`Limits`_.


Installation
============

Add the egg to your buildout, or to the ``install_requires`` of the package
that declares the field::

    [buildout]

    ...

    eggs =
        imio.secretfield

Run ``bin/buildout`` and restart the instances.

The package is auto-included in Plone via ``z3c.autoinclude.plugin``, so no
ZCML slug is needed. There is no add-on to activate in Site Setup: the field
works as soon as the egg is there.


Declaring a secret field
========================

On a Dexterity content type::

    from imio.secretfield import SecretField
    from plone.supermodel import model


    class IWebService(model.Schema):

        password = SecretField(title="Password", required=False)

In the registry, with a schema interface::

    from imio.secretfield import SecretField
    from zope.interface import Interface


    class IGatewaySettings(Interface):

        api_key = SecretField(title="API key", required=False, hint_length=4)

A secret field holds a ``Secret``, or ``None`` when no secret is stored. A
secret field has no default value.


Reading and writing a secret in code
====================================

A ``Secret`` shows a mask wherever something prints it. Code gets the plain
text on purpose, with ``reveal()``::

    >>> from imio.secretfield import Secret
    >>> secret = Secret("s3cr3t")
    >>> str(secret)
    '********'
    >>> secret
    Secret('********')
    >>> secret.reveal()
    's3cr3t'

So a read site looks like this::

    if service.password:
        requests.get(url, auth=(service.username, service.password.reveal()))

To store a secret from code, wrap the plain text::

    service.password = Secret("s3cr3t")
    api.portal.set_registry_record(name, Secret("s3cr3t"))

To store no secret, set ``None``. ``api.portal.set_registry_record`` refuses
``None``, so write to the registry itself::

    api.portal.get_tool("portal_registry")[name] = None

A ``Secret`` always holds a value:
``Secret("")`` raises ``ValueError``. Two secrets are equal when their plain
texts are equal. A ``Secret`` is never equal to a ``str``.


What an editor sees
===================

The widget never shows the stored value. Its stylesheet and script are static
files of the package (``++plone++imio.secretfield``), that the widget links
itself: no GenericSetup profile is needed. It uses the Bootstrap 5 variables
of the theme.

When no value is stored, the edit form shows a password input. The eye button
shows the typed text; it never shows a stored value.

When a value is stored, the edit form shows a locked box with a mask
(``••••••••``) and the hint, if the field asks for one. Then:

- **Keep**: the editor clicks nothing. The stored secret stays, and the save
  writes nothing for this field.
- **Replace**: the editor clicks "Replace" and types a new value. Spaces
  around the value are removed. "Cancel" closes the input and clears it.
- **Delete**: the editor clicks "Delete", when the field is not required. The
  mask is struck through until the save. "Cancel" keeps the value.

Hidden replace and delete checkboxes send the choice of the editor. When a
value is stored, the typed text counts only with the replace checkbox: a
value that a password manager puts in the input is ignored. A typed value
wins over the delete checkbox.

When the form shows again after an error, the typed value is not in the page.
The widget keeps the action of the editor and asks to type the value again.

A required secret field accepts an empty input when a value is stored.

The view of the content shows the locked box, or that no value is stored. A screen reader reads the status: a value is stored, or no value
is stored.


The hint
--------

API keys are hard to tell apart when the form shows nothing. A field can ask
for a hint, the last characters of the stored value::

    api_key = SecretField(title="API key", hint_length=4)

The status then reads: a value is stored, it ends with "cdef". The default is
``hint_length=0``: no hint. Do not set a hint on a field that holds
passwords. Everyone who can see the field in the view of the content sees the
hint.

The status shows no hint when the hint is more than half of the value. With
``hint_length=4``, a value of 7 characters or less has no hint.


Leak paths
==========

==============================  ==============================================
Place                           What it shows
==============================  ==============================================
Edit form, add form             The mask and the hint. The input is always
                                empty.
View of the content             The mask and the hint.
Registry control panels         The status, as in the edit form.
``portal_registry`` listing     The mask.
REST API                        Nothing, unless the field asks for it.
``registry.xml`` export         An empty value. See `GenericSetup`_.
Diff of two versions            "Changed", with the mask on both sides.
Search index                    The status text, never the value.
URL to the field                Nothing. Zope refuses to publish a Secret.
WebDAV, RFC 822 message         Nothing. An upload cannot set the field.
Logs, tracebacks, audit logs    The mask.
Error log, on a failed save     The typed text is hidden.
==============================  ==============================================


REST API
========

By default the REST API does not know a secret field:

- a response for a content item leaves the field out, also for ``@search``
  with full objects;
- a request that names the field does not change it. The rest of the request
  is applied.

So a client can read an item, change it and send the whole body back: the
secrets stay.

A content type with a required secret field cannot be created through the
REST API, unless the field has the option below.

A field can ask to be in the REST API::

    shared_key = SecretField(title="Shared key", rest_api=True)

The REST API then handles it like each other field:

- a response holds the plain text, for each user who can read the field.
  Without a read permission on the field, that is each user who can view the
  content. See `Restricting a secret field`_;
- a user who can write the field can set it: a text replaces the stored
  secret, ``null`` or an empty text deletes it. A required field refuses
  them.

Some parts of plone.restapi do less:

- ``@types`` still lists a field without ``rest_api`` in the schema of the
  content type, with its title and its description.
- On the site root, a request with ``null`` for a field without ``rest_api``
  deletes the stored secret.

- ``@controlpanels`` cannot leave a field out. A field without ``rest_api``
  is ``null`` there, and a request that names it is refused with a 400 error.
  So a client must not send such a field back. This endpoint checks no
  permission per field: with ``rest_api``, each user who can open the control
  panels gets the plain text.
- ``@registry`` does not know the field of a record. It gives ``null`` for
  every secret, with or without ``rest_api``. It cannot set a secret: a text
  fails with a 500 error and changes nothing. ``null`` deletes the stored
  secret, even when the field is required.


Restricting a secret field
==========================

A secret field follows the permissions of its content: a user who can edit
the content can replace the secret. To keep a field for site managers, use
the directives of Dexterity::

    from imio.secretfield import SecretField
    from plone.autoform import directives
    from plone.supermodel import model


    class IWebService(model.Schema):

        directives.read_permission(password="cmf.ManagePortal")
        directives.write_permission(password="cmf.ManagePortal")
        password = SecretField(title="Password", required=False)

Other users then do not see the field: not in the forms, not in the view of
the content, not in the REST API.


GenericSetup
============

An export of the registry writes an empty value for a secret record.

A profile can set a secret on purpose::

    <record name="my.package.IGatewaySettings.api_key">
      <value>s3cr3t</value>
    </record>

A profile that registers the records of an interface keeps the stored
secrets::

    <records interface="my.package.IGatewaySettings" />

**An import of a full registry export resets the secret records to no
secret.** The export holds an empty value for them, and the import of an
empty value stores no secret. Type the secrets again after such an import.


Moving existing values to a secret field
========================================

A field that was a ``TextLine`` or a ``Password`` holds a ``str``. When it
becomes a ``SecretField``, an upgrade step must convert the stored values.
Until it runs, the forms and the views that show the field fail, and the code
that calls ``reveal()`` fails too.

The package has two helpers for the upgrade step, in
``imio.secretfield.migration``. Both are safe to run twice, and neither logs
a value.

For an attribute of a content object::

    from imio.secretfield.migration import convert_attribute

    for brain in api.content.find(portal_type="WebService"):
        convert_attribute(brain.getObject(), "password")

A text becomes a ``Secret``, an empty text becomes no secret. The helper
returns ``True`` when the attribute changed.

For the registry records of a schema interface::

    from imio.secretfield.migration import convert_registry_records

    convert_registry_records(IGatewaySettings)

The helper converts the record of each secret field of the interface, and
returns the names of the records that changed. Give ``prefix`` when the
records do not use the name of the interface as prefix.

**Call it before the registry registers the interface again**, so before the
upgrade step imports ``registry.xml``. The registry drops a plain text that
it finds in a secret record.


Limits
======

- **No encryption at rest.** The plain text is in the ZODB. A copy of the
  database, or a backup, holds every secret. Encryption is planned inside the
  ``Secret`` object, so the code of the adopters will not change.
- **Version history keeps old secrets.** On a content type with versioning,
  each version holds the secret of its time, and a revert brings the old
  secret back.
- **A manager with access to the code can reveal a secret.** The field
  protects against leaks, not against the people who run the site.
- **No secret field in an object field or a datagrid row.** The widget
  cannot find the stored secret there, so it refuses to work.
- **Remove the secret records and attributes before you remove the egg.**
  The database refers to the classes of this package.


Development
===========

See ``DEVELOP.rst``. ``CONTEXT.md`` holds the glossary, and ``docs/adr`` the
design decisions.
