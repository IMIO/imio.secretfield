"""The secret field of a registry record."""

from imio.secretfield.field import SecretField
from imio.secretfield.interfaces import ISecretField
from plone.registry.field import DisallowedProperty
from plone.registry.field import PersistentField
from plone.registry.field import StubbornProperty
from plone.registry.interfaces import IPersistentField
from zope.component import adapter
from zope.interface import implementer


class PersistentSecretField(PersistentField, SecretField):
    """The registry stores this field with the record."""


@implementer(IPersistentField)
@adapter(ISecretField)
def persistent_secret_field(field):
    """Return a persistent copy of a secret field.

    The registry keeps the field that it gets, so it must not get the field
    of the schema.
    """
    if IPersistentField.providedBy(field):
        return field
    ignored = DisallowedProperty.uses + StubbornProperty.uses
    persistent_field = PersistentSecretField.__new__(PersistentSecretField)
    persistent_field.__dict__.update(
        {name: value for name, value in field.__dict__.items() if name not in ignored}
    )
    return persistent_field
