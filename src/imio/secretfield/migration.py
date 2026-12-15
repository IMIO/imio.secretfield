"""Helpers that turn stored plain texts into Secrets.

An adopter calls them in an upgrade step, after a text field of its schema
became a secret field.
"""

from Acquisition import aq_base
from imio.secretfield.interfaces import ISecretField
from imio.secretfield.registry import PersistentSecretField
from imio.secretfield.secret import Secret
from plone.registry import Record
from plone.registry.interfaces import IPersistentField
from plone.registry.interfaces import IRegistry
from zope.component import getUtility
from zope.schema import getFieldsInOrder


def _secret(value):
    """Return the Secret for a stored value. An empty text gives no secret."""
    if value is None or isinstance(value, Secret):
        return value
    if value == "":
        return None
    return Secret(value)


def convert_attribute(obj, name):
    """Turn the plain text in an attribute of an object into a Secret.

    An empty text becomes no secret. The helper reads the attribute of the
    object itself, not of a parent.

    Return True when the attribute changed.
    """
    value = getattr(aq_base(obj), name, None)
    secret = _secret(value)
    if secret is value:
        return False
    setattr(obj, name, secret)
    return True


def convert_registry_records(interface, prefix=None):
    """Turn the records of the secret fields of an interface into secret records.

    A record that holds a plain text gets the persistent secret field and the
    Secret. An empty text becomes no secret. A missing record is created with
    no secret. The records of the other fields of the interface do not change.

    Call this helper before the registry registers the interface again. The
    registry drops a plain text that it finds in a secret record.

    Return the names of the records that changed.
    """
    registry = getUtility(IRegistry)
    if prefix is None:
        prefix = interface.__identifier__
    if not prefix.endswith("."):
        prefix += "."

    changed = []
    for name, field in getFieldsInOrder(interface):
        if not ISecretField.providedBy(field):
            continue
        record_name = prefix + name
        record = registry.records.get(record_name)
        value = None if record is None else record.value
        secret = _secret(value)
        if (
            record is not None
            and isinstance(record.field, PersistentSecretField)
            and secret is value
        ):
            continue
        persistent_field = IPersistentField(field)
        persistent_field.interfaceName = interface.__identifier__
        persistent_field.fieldName = name
        registry.records[record_name] = Record(persistent_field, secret)
        changed.append(record_name)
    return changed
