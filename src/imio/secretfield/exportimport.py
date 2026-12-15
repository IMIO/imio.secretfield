"""Export and import: the registry in GenericSetup, content in RFC 822."""

from imio.secretfield.interfaces import ISecretField
from imio.secretfield.registry import PersistentSecretField
from plone.app.registry.exportimport.fields import PersistentFieldHandler
from plone.rfc822.interfaces import IFieldMarshaler
from plone.supermodel.interfaces import IToUnicode
from zope.component import adapter
from zope.interface import implementer
from zope.interface import Interface


@implementer(IToUnicode)
@adapter(ISecretField)
class SecretToUnicode:
    """Write a blank value for a Secret.

    An export holds no plain text and no mask. An import of the mask would
    store the mask as a Secret.
    """

    def __init__(self, context):
        self.context = context

    def toUnicode(self, value):
        return ""


PersistentSecretFieldHandler = PersistentFieldHandler(PersistentSecretField)


@implementer(IFieldMarshaler)
@adapter(Interface, ISecretField)
def no_marshaler(context, field):
    """Give no marshaler for a secret field.

    The RFC 822 message of a content item, which WebDAV uses, then leaves the
    field out and cannot set it. The stock marshaler writes the mask, and an
    upload of that message stores the mask as a Secret.
    """
    return None
